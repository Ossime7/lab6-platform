package com.edu.notification.domain;
import jakarta.persistence.*;
import java.time.Instant;
@Entity
@Table(name = "notifications")
public class NotificationEntity {
    @Id @GeneratedValue(strategy = GenerationType.IDENTITY) private Long id;
    private Long enrollmentId;
    @Column(nullable = false) private Long userId;
    @Column(nullable = false) private Long courseId;
    @Column(nullable = false, columnDefinition = "TEXT") private String message;
    @Column(nullable = false) private String status;
    @Column(nullable = false) private String actionType;
    private String sourceEventId;
    @Column(nullable = false) private Instant createdAt = Instant.now();

    public NotificationEntity() {}
    public NotificationEntity(Long enrollmentId, Long userId, Long courseId, String message, String status, String actionType, String sourceEventId) {
        this.enrollmentId = enrollmentId; this.userId = userId; this.courseId = courseId; this.message = message; this.status = status; this.actionType = actionType; this.sourceEventId = sourceEventId;
    }
    public Long getId() { return id; }
    public Long getEnrollmentId() { return enrollmentId; }
    public Long getUserId() { return userId; }
    public Long getCourseId() { return courseId; }
    public String getMessage() { return message; }
    public String getStatus() { return status; }
    public String getActionType() { return actionType; }
    public String getSourceEventId() { return sourceEventId; }
    public Instant getCreatedAt() { return createdAt; }
}
