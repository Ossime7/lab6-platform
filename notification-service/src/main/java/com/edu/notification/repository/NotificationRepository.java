package com.edu.notification.repository;
import com.edu.notification.domain.NotificationEntity;
import org.springframework.data.jpa.repository.JpaRepository;
public interface NotificationRepository extends JpaRepository<NotificationEntity, Long> {
    long countByActionType(String actionType);
}
