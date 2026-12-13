package com.edu.notification.repository;
import com.edu.notification.domain.OperationIdempotencyEntity;
import org.springframework.data.jpa.repository.JpaRepository;
public interface OperationIdempotencyRepository extends JpaRepository<OperationIdempotencyEntity, String> {}
