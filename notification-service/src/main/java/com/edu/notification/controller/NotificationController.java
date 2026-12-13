package com.edu.notification.controller;

import com.edu.notification.config.RabbitTopologyConfig;
import com.edu.notification.dto.CreateNotificationRequest;
import com.edu.notification.dto.NotificationOfferResponse;
import com.edu.notification.messaging.EnrollmentConfirmedListener;
import com.edu.notification.repository.InboxMessageRepository;
import com.edu.notification.repository.NotificationRepository;
import com.edu.notification.repository.OperationIdempotencyRepository;
import com.edu.notification.service.NotificationHandlerService;
import jakarta.validation.Valid;
import org.springframework.amqp.core.AmqpAdmin;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.server.ResponseStatusException;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

@RestController
@RequestMapping("/api")
public class NotificationController {
    private final NotificationHandlerService handlerService;
    private final EnrollmentConfirmedListener listener;
    private final NotificationRepository notificationRepository;
    private final InboxMessageRepository inboxRepository;
    private final OperationIdempotencyRepository opIdempotencyRepository;
    private final AmqpAdmin amqpAdmin;

    public NotificationController(NotificationHandlerService handlerService, EnrollmentConfirmedListener listener, NotificationRepository notificationRepository, InboxMessageRepository inboxRepository, OperationIdempotencyRepository opIdempotencyRepository, AmqpAdmin amqpAdmin) {
        this.handlerService = handlerService;
        this.listener = listener;
        this.notificationRepository = notificationRepository;
        this.inboxRepository = inboxRepository;
        this.opIdempotencyRepository = opIdempotencyRepository;
        this.amqpAdmin = amqpAdmin;
    }

    @GetMapping("/notifications/offer")
    public ResponseEntity<?> getNotificationTemplate(@RequestParam(defaultValue = "1") Long courseId, @RequestHeader(defaultValue = "2.0") String apiVersion) {
        return ResponseEntity.ok(new NotificationOfferResponse(courseId, "Вы записаны на курс ID: " + courseId));
    }

    @PostMapping("/notifications/create")
    public ResponseEntity<?> createNotification(@RequestHeader(required = false) String idempotencyKey, @Valid @RequestBody CreateNotificationRequest request) {
        try {
            return ResponseEntity.ok(handlerService.createOperationIdempotent(idempotencyKey, request));
        } catch (ResponseStatusException ex) {
            return ResponseEntity.status(ex.getStatusCode()).body(Map.of("code", ex.getStatusCode().toString(), "message", ex.getReason()));
        }
    }

    @GetMapping("/notifications")
    public ResponseEntity<List<?>> listNotifications() {
        return ResponseEntity.ok(handlerService.getAllNotifications());
    }

    @PostMapping("/debug/config")
    public Map<String, Object> configure(
            @RequestParam(required = false) Boolean inboxEnabled,
            @RequestParam(required = false) Boolean crashBeforeAckOnce,
            @RequestParam(defaultValue = "false") boolean resetCounters) {
        listener.configure(inboxEnabled, crashBeforeAckOnce, resetCounters);
        return getStats();
    }

    @GetMapping("/debug/stats")
    public Map<String, Object> getStats() {
        Map<String, Object> stats = new LinkedHashMap<>(listener.counters());
        stats.put("inboxCount", inboxRepository.count());
        stats.put("createdByEventCount", notificationRepository.countByActionType("CREATED_BY_EVENT"));
        stats.put("createdByOperationCount", notificationRepository.countByActionType("CREATED_BY_OPERATION"));
        stats.put("notifications", handlerService.getAllNotifications());
        return stats;
    }

    @PostMapping("/debug/reset-db")
    public Map<String, Object> resetDb() {
        inboxRepository.deleteAll();
        notificationRepository.deleteAll();
        opIdempotencyRepository.deleteAll();
        try {
            amqpAdmin.purgeQueue(RabbitTopologyConfig.CONFIRMED_QUEUE, false);
            amqpAdmin.purgeQueue(RabbitTopologyConfig.DLQ_QUEUE_NAME, false);
        } catch (Exception ignored) {}

        // ИСПРАВЛЕНО: теперь передаем 3 аргумента (включаем Inbox, отключаем краш, сбрасываем счетчики)
        listener.configure(true, false, true);
        return getStats();
    }
}