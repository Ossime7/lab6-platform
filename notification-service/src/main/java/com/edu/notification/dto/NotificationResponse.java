package com.edu.notification.dto;

import com.edu.notification.domain.NotificationEntity;
import java.time.Instant;

public record NotificationResponse(Long id, Long enrollmentId, Long userId, Long courseId, String message, String status, String actionType, String sourceEventId, Instant createdAt) {
    public static NotificationResponse fromEntity(NotificationEntity e) {
        return new NotificationResponse(e.getId(), e.getEnrollmentId(), e.getUserId(), e.getCourseId(), e.getMessage(), e.getStatus(), e.getActionType(), e.getSourceEventId(), e.getCreatedAt());
    }
}
