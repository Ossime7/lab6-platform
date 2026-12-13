package com.edu.notification.domain;
import jakarta.persistence.*;
import java.time.Instant;
@Entity @Table(name = "operation_idempotency")
public class OperationIdempotencyEntity {
    @Id @Column(name = "idempotency_key", length = 128) private String idempotencyKey;
    @Column(nullable = false) private String requestHash;
    @Column(nullable = false, columnDefinition = "TEXT") private String responseJson;
    @Column(nullable = false) private Instant createdAt = Instant.now();
    public OperationIdempotencyEntity() {}
    public OperationIdempotencyEntity(String idempotencyKey, String requestHash, String responseJson) { this.idempotencyKey = idempotencyKey; this.requestHash = requestHash; this.responseJson = responseJson; }
    public String getIdempotencyKey() { return idempotencyKey; }
    public String getRequestHash() { return requestHash; }
    public String getResponseJson() { return responseJson; }
}
