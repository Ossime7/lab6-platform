package com.edu.notification.service;

import com.edu.notification.domain.InboxMessageEntity;
import com.edu.notification.domain.NotificationEntity;
import com.edu.notification.domain.OperationIdempotencyEntity;
import com.edu.notification.dto.CreateNotificationRequest;
import com.edu.notification.dto.NotificationOfferResponse;
import com.edu.notification.dto.NotificationResponse;
import com.edu.notification.repository.InboxMessageRepository;
import com.edu.notification.repository.NotificationRepository;
import com.edu.notification.repository.OperationIdempotencyRepository;
import com.fasterxml.jackson.databind.ObjectMapper;
import jakarta.persistence.EntityManager;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.server.ResponseStatusException;
import javax.sql.DataSource;
import java.sql.Connection;
import java.util.List;
import java.util.Optional;
import java.util.UUID;

@Service
public class NotificationHandlerService {
    public static final String HANDLER_CONFIRMED = "notification-confirmed-handler";
    private final InboxMessageRepository inboxRepository;
    private final NotificationRepository notificationRepository;
    private final OperationIdempotencyRepository opIdempotencyRepository;
    private final EntityManager entityManager;
    private final ObjectMapper objectMapper;
    private final boolean isPostgres;

    public NotificationHandlerService(InboxMessageRepository inboxRepository, NotificationRepository notificationRepository, OperationIdempotencyRepository opIdempotencyRepository, EntityManager entityManager, ObjectMapper objectMapper, DataSource dataSource) {
        this.inboxRepository = inboxRepository; this.notificationRepository = notificationRepository; this.opIdempotencyRepository = opIdempotencyRepository; this.entityManager = entityManager; this.objectMapper = objectMapper;
        boolean pg = false;
        try (Connection conn = dataSource.getConnection()) { pg = conn.getMetaData().getDatabaseProductName().toLowerCase().contains("postgres"); } catch (Exception ignored) {}
        this.isPostgres = pg;
    }

    @Transactional
    public boolean createNotificationIdempotently(UUID eventId, String handlerId, Long enrollmentId, Long userId, Long courseId, String actionType, boolean inboxEnabled) {
        if (isPostgres) {
            entityManager.createNativeQuery("SELECT pg_advisory_xact_lock(hashtext(:lockKey))")
                    .setParameter("lockKey", eventId.toString() + ":" + handlerId)
                    .getSingleResult();
        }

        // ВОТ ЗДЕСЬ МЫ ДОБАВИЛИ ПРОВЕРКУ ФЛАГА
        if (inboxEnabled) {
            if (inboxRepository.existsByEventIdAndHandlerId(eventId, handlerId)) {
                return false;
            }
            inboxRepository.saveAndFlush(new InboxMessageEntity(eventId, handlerId));
        }

        notificationRepository.saveAndFlush(new NotificationEntity(
                enrollmentId, userId, courseId, "Вы успешно записаны на курс ID: " + courseId, "SENT", actionType, eventId.toString()
        ));
        return true;
    }

    @Transactional
    public NotificationResponse createOperationIdempotent(String idempotencyKey, CreateNotificationRequest request) {
        if (idempotencyKey == null || idempotencyKey.isBlank()) throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "Idempotency-Key is required");
        if (isPostgres) entityManager.createNativeQuery("SELECT pg_advisory_xact_lock(hashtext(:key))").setParameter("key", idempotencyKey).getSingleResult();
        String requestHash = "userId=" + request.userId() + ";courseId=" + request.courseId() + ";message=" + request.message();
        Optional<OperationIdempotencyEntity> existing = opIdempotencyRepository.findById(idempotencyKey);
        if (existing.isPresent()) {
            OperationIdempotencyEntity record = existing.get();
            if (!record.getRequestHash().equals(requestHash)) throw new ResponseStatusException(HttpStatus.CONFLICT, "Idempotency-Key reused");
            try { return objectMapper.readValue(record.getResponseJson(), NotificationResponse.class); } catch (Exception e) { throw new RuntimeException(e); }
        }
        NotificationEntity saved = notificationRepository.saveAndFlush(new NotificationEntity(null, request.userId(), request.courseId(), request.message(), "SENT", "CREATED_BY_OPERATION", null));
        NotificationResponse response = NotificationResponse.fromEntity(saved);
        try { opIdempotencyRepository.saveAndFlush(new OperationIdempotencyEntity(idempotencyKey, requestHash, objectMapper.writeValueAsString(response))); } catch (Exception e) { throw new RuntimeException(e); }
        return response;
    }

    @Transactional(readOnly = true)
    public List<NotificationResponse> getAllNotifications() {
        return notificationRepository.findAll().stream().map(NotificationResponse::fromEntity).toList();
    }
}
