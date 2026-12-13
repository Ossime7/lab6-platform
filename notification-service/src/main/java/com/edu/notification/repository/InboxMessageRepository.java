package com.edu.notification.repository;
import com.edu.notification.domain.InboxMessageEntity;
import org.springframework.data.jpa.repository.JpaRepository;
import java.util.UUID;
public interface InboxMessageRepository extends JpaRepository<InboxMessageEntity, Long> {
    boolean existsByEventIdAndHandlerId(UUID eventId, String handlerId);
}
