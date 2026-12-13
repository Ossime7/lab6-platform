package com.edu.notification.messaging;

import com.edu.notification.config.RabbitTopologyConfig;
import com.edu.notification.service.NotificationHandlerService;
import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.rabbitmq.client.Channel;
import org.springframework.amqp.core.Message;
import org.springframework.amqp.rabbit.annotation.RabbitListener;
import org.springframework.stereotype.Component;
import java.nio.charset.StandardCharsets;
import java.util.Map;
import java.util.UUID;
import java.util.concurrent.atomic.AtomicBoolean;
import java.util.concurrent.atomic.AtomicInteger;

@Component
public class EnrollmentConfirmedListener {
    private final NotificationHandlerService handlerService;
    private final ObjectMapper objectMapper;
    private final AtomicBoolean crashBeforeAckOnce = new AtomicBoolean(false);
    private final AtomicBoolean inboxEnabled = new AtomicBoolean(true);
    private final AtomicInteger deliveryCount = new AtomicInteger(0);
    private final AtomicInteger duplicateSkippedCount = new AtomicInteger(0);

    public EnrollmentConfirmedListener(NotificationHandlerService handlerService, ObjectMapper objectMapper) { this.handlerService = handlerService; this.objectMapper = objectMapper; }

    public void configure(Boolean inboxEnabled, Boolean crashBeforeAckOnce, boolean resetCounters) {
        if (inboxEnabled != null) this.inboxEnabled.set(inboxEnabled);
        if (crashBeforeAckOnce != null) this.crashBeforeAckOnce.set(crashBeforeAckOnce);
        if (resetCounters) {
            deliveryCount.set(0);
            duplicateSkippedCount.set(0);
        }
    }

    public Map<String, Object> counters() { return Map.of("crashBeforeAckOnce", crashBeforeAckOnce.get(), "deliveryCount", deliveryCount.get(), "duplicateSkippedCount", duplicateSkippedCount.get()); }

    @RabbitListener(queues = RabbitTopologyConfig.CONFIRMED_QUEUE)
    public void onEnrollmentConfirmed(Message message, Channel channel) throws Exception {
        long tag = message.getMessageProperties().getDeliveryTag();
        deliveryCount.incrementAndGet();
        try {
            JsonNode root = objectMapper.readTree(new String(message.getBody(), StandardCharsets.UTF_8));
            String eventIdStr = root.path("eventId").asText("");
            long enrollmentId = root.path("enrollmentId").asLong(-1);
            long courseId = root.path("courseId").asLong(-1);
            long userId = root.path("userId").asLong(-1);
            if (eventIdStr.isBlank() || enrollmentId <= 0 || courseId <= 0 || userId <= 0) { channel.basicReject(tag, false); return; }
            boolean created = handlerService.createNotificationIdempotently(
                    UUID.fromString(eventIdStr),
                    NotificationHandlerService.HANDLER_CONFIRMED,
                    enrollmentId, userId, courseId, "CREATED_BY_EVENT", inboxEnabled.get());
            if (!created) duplicateSkippedCount.incrementAndGet();
            if (crashBeforeAckOnce.compareAndSet(true, false)) { channel.basicNack(tag, false, true); return; }
            channel.basicAck(tag, false);
        } catch (Exception ex) { channel.basicReject(tag, false); }
    }
}
