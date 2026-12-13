import os
from pathlib import Path

BASE_DIR = Path(__file__).parent

FILES = {
    # =========================================================================
    # DOCKER COMPOSE
    # =========================================================================
    "docker-compose.yml": """services:
  enrollment-postgres:
    image: postgres:16-alpine
    container_name: edu_enrollment_pg_lab5
    environment:
      POSTGRES_DB: enrollment_db
      POSTGRES_USER: ${DB_USER:-postgres}
      POSTGRES_PASSWORD: ${DB_PASSWORD:-postgres}
    ports:
      - "5434:5432"
    volumes:
      - pgdata_enrollment_lab5:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U postgres -d enrollment_db"]
      interval: 3s
      timeout: 3s
      retries: 15

  notification-postgres:
    image: postgres:16-alpine
    container_name: edu_notification_pg_lab5
    environment:
      POSTGRES_DB: notification_db
      POSTGRES_USER: ${DB_USER:-postgres}
      POSTGRES_PASSWORD: ${DB_PASSWORD:-postgres}
    ports:
      - "5435:5432"
    volumes:
      - pgdata_notification_lab5:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U postgres -d notification_db"]
      interval: 3s
      timeout: 3s
      retries: 15

  catalog-postgres:
    image: postgres:16-alpine
    container_name: edu_catalog_pg_lab5
    environment:
      POSTGRES_DB: catalog_db
      POSTGRES_USER: ${DB_USER:-postgres}
      POSTGRES_PASSWORD: ${DB_PASSWORD:-postgres}
    ports:
      - "5436:5432"
    volumes:
      - pgdata_catalog_lab5:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U postgres -d catalog_db"]
      interval: 3s
      timeout: 3s
      retries: 15

  payment-postgres:
    image: postgres:16-alpine
    container_name: edu_payment_pg_lab5
    environment:
      POSTGRES_DB: payment_db
      POSTGRES_USER: ${DB_USER:-postgres}
      POSTGRES_PASSWORD: ${DB_PASSWORD:-postgres}
    ports:
      - "5437:5432"
    volumes:
      - pgdata_payment_lab5:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U postgres -d payment_db"]
      interval: 3s
      timeout: 3s
      retries: 15

  rabbitmq:
    image: rabbitmq:3.13-management-alpine
    container_name: edu_rabbitmq_lab5
    ports:
      - "5672:5672"
      - "15672:15672"
    volumes:
      - rabbitmq_data_lab5:/var/lib/rabbitmq
    healthcheck:
      test: ["CMD", "rabbitmq-diagnostics", "-q", "ping"]
      interval: 5s
      timeout: 5s
      retries: 15

  catalog:
    build:
      context: ./catalog
    container_name: catalog_service_lab5
    ports:
      - "8081:8081"
    environment:
      SERVER_PORT: 8081
      SPRING_DATASOURCE_URL: jdbc:postgresql://catalog-postgres:5432/catalog_db
      SPRING_DATASOURCE_USERNAME: ${DB_USER:-postgres}
      SPRING_DATASOURCE_PASSWORD: ${DB_PASSWORD:-postgres}
      SPRING_RABBITMQ_HOST: rabbitmq
    depends_on:
      catalog-postgres:
        condition: service_healthy
      rabbitmq:
        condition: service_healthy

  payment-service:
    build:
      context: ./payment-service
    container_name: payment_service_lab5
    ports:
      - "8085:8085"
    environment:
      SERVER_PORT: 8085
      SPRING_DATASOURCE_URL: jdbc:postgresql://payment-postgres:5432/payment_db
      SPRING_DATASOURCE_USERNAME: ${DB_USER:-postgres}
      SPRING_DATASOURCE_PASSWORD: ${DB_PASSWORD:-postgres}
      SPRING_RABBITMQ_HOST: rabbitmq
    depends_on:
      payment-postgres:
        condition: service_healthy
      rabbitmq:
        condition: service_healthy

  notification-service:
    build:
      context: ./notification-service
    container_name: notification_service_lab5
    ports:
      - "8083:8083"
    environment:
      SERVER_PORT: 8083
      SPRING_DATASOURCE_URL: jdbc:postgresql://notification-postgres:5432/notification_db
      SPRING_DATASOURCE_USERNAME: ${DB_USER:-postgres}
      SPRING_DATASOURCE_PASSWORD: ${DB_PASSWORD:-postgres}
      SPRING_RABBITMQ_HOST: rabbitmq
    depends_on:
      notification-postgres:
        condition: service_healthy
      rabbitmq:
        condition: service_healthy

  enrollment:
    build:
      context: ./enrollment
    container_name: enrollment_service_lab5
    ports:
      - "8082:8082"
    environment:
      SERVER_PORT: 8082
      CATALOG_SERVICE_URL: ${CATALOG_SERVICE_URL:-http://catalog:8081}
      NOTIFICATION_SERVICE_URL: ${NOTIFICATION_SERVICE_URL:-http://notification-service:8083}
      SPRING_DATASOURCE_URL: jdbc:postgresql://enrollment-postgres:5432/enrollment_db
      SPRING_DATASOURCE_USERNAME: ${DB_USER:-postgres}
      SPRING_DATASOURCE_PASSWORD: ${DB_PASSWORD:-postgres}
      SPRING_RABBITMQ_HOST: rabbitmq
      RELAY_INSTANCE_ID: relay-1
      RELAY_ENABLED: "true"
    depends_on:
      enrollment-postgres:
        condition: service_healthy
      rabbitmq:
        condition: service_healthy
      catalog:
        condition: service_started
      payment-service:
        condition: service_started
      notification-service:
        condition: service_started

  api-gateway:
    build:
      context: ./api-gateway
    container_name: api_gateway_lab5
    ports:
      - "8080:8080"
    environment:
      SERVER_PORT: 8080
      CATALOG_SERVICE_URL: http://catalog:8081
      ENROLLMENT_SERVICE_URL: http://enrollment:8082
      NOTIFICATION_SERVICE_URL: http://notification-service:8083
      PAYMENT_SERVICE_URL: http://payment-service:8085
    depends_on:
      catalog:
        condition: service_started
      enrollment:
        condition: service_started
      notification-service:
        condition: service_started
      payment-service:
        condition: service_started

volumes:
  pgdata_enrollment_lab5:
  pgdata_notification_lab5:
  pgdata_catalog_lab5:
  pgdata_payment_lab5:
  rabbitmq_data_lab5:
""",

    # =========================================================================
    # API GATEWAY
    # =========================================================================
    "api-gateway/Dockerfile": """# syntax=docker/dockerfile:1
FROM maven:3.9-eclipse-temurin-17-alpine AS builder
WORKDIR /app
COPY pom.xml .
COPY src src
RUN --mount=type=cache,target=/root/.m2 mvn clean package -DskipTests

FROM eclipse-temurin:17-jre-alpine
WORKDIR /app
RUN addgroup -S appgroup && adduser -S appuser -G appgroup
USER appuser
COPY --from=builder /app/target/*.jar app.jar
ENTRYPOINT ["java", "-jar", "app.jar"]
""",

    "api-gateway/pom.xml": """<?xml version="1.0" encoding="UTF-8"?>
<project xmlns="http://maven.apache.org/POM/4.0.0"
         xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"
         xsi:schemaLocation="http://maven.apache.org/POM/4.0.0 https://maven.apache.org/xsd/maven-4.0.0.xsd">
    <modelVersion>4.0.0</modelVersion>
    <parent>
        <groupId>org.springframework.boot</groupId>
        <artifactId>spring-boot-starter-parent</artifactId>
        <version>3.2.5</version>
        <relativePath/>
    </parent>
    <groupId>com.edu</groupId>
    <artifactId>api-gateway</artifactId>
    <version>0.0.1-SNAPSHOT</version>
    <properties>
        <java.version>17</java.version>
        <spring-cloud.version>2023.0.1</spring-cloud.version>
    </properties>
    <dependencyManagement>
        <dependencies>
            <dependency>
                <groupId>org.springframework.cloud</groupId>
                <artifactId>spring-cloud-dependencies</artifactId>
                <version>${spring-cloud.version}</version>
                <type>pom</type>
                <scope>import</scope>
            </dependency>
        </dependencies>
    </dependencyManagement>
    <dependencies>
        <dependency>
            <groupId>org.springframework.cloud</groupId>
            <artifactId>spring-cloud-starter-gateway</artifactId>
        </dependency>
        <dependency>
            <groupId>org.springframework.boot</groupId>
            <artifactId>spring-boot-starter-actuator</artifactId>
        </dependency>
        <dependency>
            <groupId>io.jsonwebtoken</groupId>
            <artifactId>jjwt-api</artifactId>
            <version>0.12.5</version>
        </dependency>
        <dependency>
            <groupId>io.jsonwebtoken</groupId>
            <artifactId>jjwt-impl</artifactId>
            <version>0.12.5</version>
            <scope>runtime</scope>
        </dependency>
        <dependency>
            <groupId>io.jsonwebtoken</groupId>
            <artifactId>jjwt-jackson</artifactId>
            <version>0.12.5</version>
            <scope>runtime</scope>
        </dependency>
    </dependencies>
    <build>
        <plugins>
            <plugin>
                <groupId>org.springframework.boot</groupId>
                <artifactId>spring-boot-maven-plugin</artifactId>
            </plugin>
        </plugins>
    </build>
</project>
""",

    "api-gateway/src/main/resources/application.yml": """server:
  port: ${SERVER_PORT:8080}
  shutdown: graceful

spring:
  application:
    name: api-gateway
  lifecycle:
    timeout-per-shutdown-phase: 15s
  cloud:
    gateway:
      default-filters:
        - AddResponseHeader=X-Via-Gateway, true
      routes:
        - id: catalog-route
          uri: ${CATALOG_SERVICE_URL:http://localhost:8081}
          predicates:
            - Path=/api/courses/**
        - id: enrollment-route
          uri: ${ENROLLMENT_SERVICE_URL:http://localhost:8082}
          predicates:
            - Path=/api/enrollments/**,/api/enrollment-offers/**,/api/notification-offers/**,/api/sagas/**
        - id: notification-route
          uri: ${NOTIFICATION_SERVICE_URL:http://localhost:8083}
          predicates:
            - Path=/api/notifications/**
        - id: payment-route
          uri: ${PAYMENT_SERVICE_URL:http://localhost:8085}
          predicates:
            - Path=/api/payments/**

jwt:
  secret: ${JWT_SECRET:edu-platform-lab5-super-secret-jwt-key-2026-hs256}
  issuer: ${JWT_ISSUER:edu-platform-auth}
  audience: ${JWT_AUDIENCE:edu-platform-api}

management:
  endpoints:
    web:
      exposure:
        include: health,info,gateway
""",

    "api-gateway/src/main/java/com/edu/gateway/GatewayApplication.java": """package com.edu.gateway;
import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
@SpringBootApplication
public class GatewayApplication {
    public static void main(String[] args) { SpringApplication.run(GatewayApplication.class, args); }
}
""",

    "api-gateway/src/main/java/com/edu/gateway/JwtGatewayFilter.java": """package com.edu.gateway;

import io.jsonwebtoken.Jwts;
import io.jsonwebtoken.security.Keys;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.cloud.gateway.filter.GatewayFilterChain;
import org.springframework.cloud.gateway.filter.GlobalFilter;
import org.springframework.core.Ordered;
import org.springframework.core.io.buffer.DataBuffer;
import org.springframework.http.HttpHeaders;
import org.springframework.http.HttpStatus;
import org.springframework.http.MediaType;
import org.springframework.http.server.reactive.ServerHttpRequest;
import org.springframework.stereotype.Component;
import org.springframework.web.server.ServerWebExchange;
import reactor.core.publisher.Mono;

import javax.crypto.SecretKey;
import java.nio.charset.StandardCharsets;

@Component
public class JwtGatewayFilter implements GlobalFilter, Ordered {
    private final SecretKey secretKey;
    private final String expectedIssuer;
    private final String expectedAudience;

    public JwtGatewayFilter(@Value("${jwt.secret}") String secret, @Value("${jwt.issuer}") String expectedIssuer, @Value("${jwt.audience}") String expectedAudience) {
        this.secretKey = Keys.hmacShaKeyFor(secret.getBytes(StandardCharsets.UTF_8));
        this.expectedIssuer = expectedIssuer;
        this.expectedAudience = expectedAudience;
    }

    @Override
    public Mono<Void> filter(ServerWebExchange exchange, GatewayFilterChain chain) {
        String path = exchange.getRequest().getURI().getPath();
        if (path.startsWith("/auth/") || path.startsWith("/actuator")) {
            return chain.filter(exchange);
        }

        String authHeader = exchange.getRequest().getHeaders().getFirst(HttpHeaders.AUTHORIZATION);
        if (authHeader == null || !authHeader.startsWith("Bearer ")) {
            return writeUnauthorized(exchange, "Missing or malformed Authorization Bearer token on Gateway");
        }

        String token = authHeader.substring(7).trim();
        try {
            Jwts.parser().verifyWith(secretKey).requireIssuer(expectedIssuer).requireAudience(expectedAudience).build().parseSignedClaims(token);
        } catch (Exception ex) {
            return writeUnauthorized(exchange, "Gateway JWT validation failed: " + ex.getMessage());
        }

        ServerHttpRequest sanitized = exchange.getRequest().mutate().headers(h -> h.remove("X-Role")).build();
        return chain.filter(exchange.mutate().request(sanitized).build());
    }

    private Mono<Void> writeUnauthorized(ServerWebExchange exchange, String message) {
        exchange.getResponse().setStatusCode(HttpStatus.UNAUTHORIZED);
        exchange.getResponse().getHeaders().setContentType(MediaType.APPLICATION_JSON);
        String body = "{\\"code\\":\\"GATEWAY_UNAUTHORIZED\\",\\"message\\":\\"" + message.replace("\\"", "'") + "\\"}";
        DataBuffer buffer = exchange.getResponse().bufferFactory().wrap(body.getBytes(StandardCharsets.UTF_8));
        return exchange.getResponse().writeWith(Mono.just(buffer));
    }

    @Override
    public int getOrder() { return -100; }
}
""",

    "api-gateway/src/main/java/com/edu/gateway/AuthTokenController.java": """package com.edu.gateway;

import io.jsonwebtoken.Jwts;
import io.jsonwebtoken.security.Keys;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.web.bind.annotation.*;
import javax.crypto.SecretKey;
import java.nio.charset.StandardCharsets;
import java.time.Instant;
import java.util.Date;
import java.util.LinkedHashMap;
import java.util.Map;

@RestController
@RequestMapping("/auth")
public class AuthTokenController {
    private final String defaultSecret;
    private final String defaultIssuer;
    private final String defaultAudience;

    public AuthTokenController(@Value("${jwt.secret}") String defaultSecret, @Value("${jwt.issuer}") String defaultIssuer, @Value("${jwt.audience}") String defaultAudience) {
        this.defaultSecret = defaultSecret;
        this.defaultIssuer = defaultIssuer;
        this.defaultAudience = defaultAudience;
    }

    public record TokenRequest(Long userId, String role, String issuer, String audience, Long ttlSeconds, Boolean invalidSignature) {}

    @PostMapping("/token")
    public Map<String, Object> issueToken(@RequestBody TokenRequest req) {
        long userId = req.userId() != null ? req.userId() : 101L;
        String role = (req.role() != null && !req.role().isBlank()) ? req.role().toUpperCase() : "STUDENT";
        String iss = (req.issuer() != null && !req.issuer().isBlank()) ? req.issuer() : defaultIssuer;
        String aud = (req.audience() != null && !req.audience().isBlank()) ? req.audience() : defaultAudience;
        long ttl = req.ttlSeconds() != null ? req.ttlSeconds() : 3600L;
        boolean badSig = Boolean.TRUE.equals(req.invalidSignature());
        String secretToUse = badSig ? "wrong-secret-key-for-negative-signature-test-2026-hs256" : defaultSecret;
        SecretKey key = Keys.hmacShaKeyFor(secretToUse.getBytes(StandardCharsets.UTF_8));
        Instant now = Instant.now();
        Instant exp = now.plusSeconds(ttl);

        String token = Jwts.builder().subject(String.valueOf(userId)).issuer(iss).audience().add(aud).and()
                .claim("userId", userId).claim("role", role).issuedAt(Date.from(now)).expiration(Date.from(exp))
                .signWith(key, Jwts.SIG.HS256).compact();

        Map<String, Object> res = new LinkedHashMap<>();
        res.put("token", token); res.put("userId", userId); res.put("role", role);
        res.put("issuer", iss); res.put("audience", aud); res.put("expiresAt", exp.toString());
        return res;
    }
}
""",

    # =========================================================================
    # CATALOG
    # =========================================================================
    "catalog/Dockerfile": """# syntax=docker/dockerfile:1
FROM maven:3.9-eclipse-temurin-17-alpine AS builder
WORKDIR /app
COPY pom.xml .
COPY src src
RUN --mount=type=cache,target=/root/.m2 mvn clean package -DskipTests

FROM eclipse-temurin:17-jre-alpine
WORKDIR /app
RUN addgroup -S appgroup && adduser -S appuser -G appgroup
USER appuser
COPY --from=builder /app/target/*.jar app.jar
ENTRYPOINT ["java", "-jar", "app.jar"]
""",

    "catalog/pom.xml": """<?xml version="1.0" encoding="UTF-8"?>
<project xmlns="http://maven.apache.org/POM/4.0.0"
         xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"
         xsi:schemaLocation="http://maven.apache.org/POM/4.0.0 https://maven.apache.org/xsd/maven-4.0.0.xsd">
    <modelVersion>4.0.0</modelVersion>
    <parent>
        <groupId>org.springframework.boot</groupId>
        <artifactId>spring-boot-starter-parent</artifactId>
        <version>3.2.5</version>
        <relativePath/>
    </parent>
    <groupId>com.edu</groupId>
    <artifactId>catalog</artifactId>
    <version>0.0.1-SNAPSHOT</version>
    <properties><java.version>17</java.version></properties>
    <dependencies>
        <dependency><groupId>org.springframework.boot</groupId><artifactId>spring-boot-starter-web</artifactId></dependency>
        <dependency><groupId>org.springframework.boot</groupId><artifactId>spring-boot-starter-data-jpa</artifactId></dependency>
        <dependency><groupId>org.postgresql</groupId><artifactId>postgresql</artifactId><scope>runtime</scope></dependency>
        <dependency><groupId>org.springframework.boot</groupId><artifactId>spring-boot-starter-amqp</artifactId></dependency>
        <dependency><groupId>org.springframework.boot</groupId><artifactId>spring-boot-starter-actuator</artifactId></dependency>
        <dependency><groupId>io.jsonwebtoken</groupId><artifactId>jjwt-api</artifactId><version>0.12.5</version></dependency>
        <dependency><groupId>io.jsonwebtoken</groupId><artifactId>jjwt-impl</artifactId><version>0.12.5</version><scope>runtime</scope></dependency>
        <dependency><groupId>io.jsonwebtoken</groupId><artifactId>jjwt-jackson</artifactId><version>0.12.5</version><scope>runtime</scope></dependency>
    </dependencies>
    <build><plugins><plugin><groupId>org.springframework.boot</groupId><artifactId>spring-boot-maven-plugin</artifactId></plugin></plugins></build>
</project>
""",

    "catalog/src/main/resources/application.yml": """server:
  port: ${SERVER_PORT:8081}
  shutdown: graceful
spring:
  application:
    name: catalog-service
  lifecycle:
    timeout-per-shutdown-phase: 15s
  datasource:
    url: ${SPRING_DATASOURCE_URL:jdbc:postgresql://localhost:5436/catalog_db}
    username: ${SPRING_DATASOURCE_USERNAME:postgres}
    password: ${SPRING_DATASOURCE_PASSWORD:postgres}
  jpa:
    hibernate:
      ddl-auto: update
    open-in-view: false
  rabbitmq:
    host: ${SPRING_RABBITMQ_HOST:localhost}
    port: ${SPRING_RABBITMQ_PORT:5672}
    username: ${SPRING_RABBITMQ_USERNAME:guest}
    password: ${SPRING_RABBITMQ_PASSWORD:guest}
    listener:
      simple:
        acknowledge-mode: manual
jwt:
  secret: ${JWT_SECRET:edu-platform-lab5-super-secret-jwt-key-2026-hs256}
  issuer: ${JWT_ISSUER:edu-platform-auth}
  audience: ${JWT_AUDIENCE:edu-platform-api}
management:
  endpoints:
    web:
      exposure:
        include: health,info
""",

    "catalog/src/main/java/com/edu/catalog/CatalogApplication.java": """package com.edu.catalog;
import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
@SpringBootApplication
public class CatalogApplication { public static void main(String[] args) { SpringApplication.run(CatalogApplication.class, args); } }
""",

    "catalog/src/main/java/com/edu/catalog/security/AuthPrincipal.java": """package com.edu.catalog.security;
public record AuthPrincipal(Long userId, String role) {
    public boolean isAdmin() { return "ADMIN".equalsIgnoreCase(role); }
    public boolean isTeacher() { return "TEACHER".equalsIgnoreCase(role); }
    public boolean isStudent() { return "STUDENT".equalsIgnoreCase(role); }
}
""",

    "catalog/src/main/java/com/edu/catalog/security/JwtService.java": """package com.edu.catalog.security;

import io.jsonwebtoken.Claims;
import io.jsonwebtoken.Jwts;
import io.jsonwebtoken.security.Keys;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;
import javax.crypto.SecretKey;
import java.nio.charset.StandardCharsets;

@Service
public class JwtService {
    private final SecretKey secretKey;
    private final String expectedIssuer;
    private final String expectedAudience;

    public JwtService(@Value("${jwt.secret}") String secret, @Value("${jwt.issuer}") String expectedIssuer, @Value("${jwt.audience}") String expectedAudience) {
        this.secretKey = Keys.hmacShaKeyFor(secret.getBytes(StandardCharsets.UTF_8));
        this.expectedIssuer = expectedIssuer;
        this.expectedAudience = expectedAudience;
    }

    public AuthPrincipal validateAndParse(String token) {
        Claims claims = Jwts.parser().verifyWith(secretKey).requireIssuer(expectedIssuer).requireAudience(expectedAudience).build().parseSignedClaims(token).getPayload();
        Number uidNum = claims.get("userId", Number.class);
        Long userId = uidNum != null ? uidNum.longValue() : Long.parseLong(claims.getSubject());
        String role = claims.get("role", String.class);
        if (role == null || role.isBlank()) throw new IllegalArgumentException("Missing role claim");
        return new AuthPrincipal(userId, role.toUpperCase());
    }
}
""",

    "catalog/src/main/java/com/edu/catalog/security/JwtAuthFilter.java": """package com.edu.catalog.security;

import com.fasterxml.jackson.databind.ObjectMapper;
import jakarta.servlet.FilterChain;
import jakarta.servlet.ServletException;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import org.springframework.http.HttpStatus;
import org.springframework.http.MediaType;
import org.springframework.stereotype.Component;
import org.springframework.web.filter.OncePerRequestFilter;
import java.io.IOException;
import java.util.Map;

@Component
public class JwtAuthFilter extends OncePerRequestFilter {
    public static final String PRINCIPAL_ATTR = "AUTH_PRINCIPAL";
    private final JwtService jwtService;
    private final ObjectMapper objectMapper;

    public JwtAuthFilter(JwtService jwtService, ObjectMapper objectMapper) {
        this.jwtService = jwtService;
        this.objectMapper = objectMapper;
    }

    @Override
    protected boolean shouldNotFilter(HttpServletRequest request) {
        String path = request.getRequestURI();
        return path.startsWith("/api/debug") || path.startsWith("/api/simulation") || path.startsWith("/actuator");
    }

    @Override
    protected void doFilterInternal(HttpServletRequest request, HttpServletResponse response, FilterChain filterChain) throws ServletException, IOException {
        String authHeader = request.getHeader("Authorization");
        if (authHeader == null || !authHeader.startsWith("Bearer ")) {
            writeError(response, HttpStatus.UNAUTHORIZED, "UNAUTHORIZED", "Missing token");
            return;
        }
        try {
            AuthPrincipal principal = jwtService.validateAndParse(authHeader.substring(7).trim());
            request.setAttribute(PRINCIPAL_ATTR, principal);
        } catch (Exception ex) {
            writeError(response, HttpStatus.UNAUTHORIZED, "INVALID_JWT", "JWT validation failed: " + ex.getMessage());
            return;
        }
        filterChain.doFilter(request, response);
    }

    private void writeError(HttpServletResponse response, HttpStatus status, String code, String message) throws IOException {
        response.setStatus(status.value());
        response.setContentType(MediaType.APPLICATION_JSON_VALUE);
        objectMapper.writeValue(response.getWriter(), Map.of("code", code, "message", message));
    }
}
""",

    "catalog/src/main/java/com/edu/catalog/config/RabbitConfig.java": """package com.edu.catalog.config;

import org.springframework.amqp.core.*;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;

@Configuration
public class RabbitConfig {
    public static final String SAGA_EXCHANGE = "edu.saga.exchange";
    public static final String CATALOG_COMMANDS_QUEUE = "catalog.commands.queue";
    public static final String CATALOG_COMMANDS_RK = "catalog.command";
    public static final String SAGA_REPLIES_QUEUE = "saga.replies.queue";
    public static final String SAGA_REPLIES_RK = "saga.reply";

    @Bean public DirectExchange sagaExchange() { return ExchangeBuilder.directExchange(SAGA_EXCHANGE).durable(true).build(); }
    @Bean public Queue catalogCommandsQueue() { return QueueBuilder.durable(CATALOG_COMMANDS_QUEUE).build(); }
    @Bean public Queue sagaRepliesQueue() { return QueueBuilder.durable(SAGA_REPLIES_QUEUE).build(); }
    @Bean public Binding catalogCommandsBinding(Queue catalogCommandsQueue, DirectExchange sagaExchange) { return BindingBuilder.bind(catalogCommandsQueue).to(sagaExchange).with(CATALOG_COMMANDS_RK); }
    @Bean public Binding sagaRepliesBinding(Queue sagaRepliesQueue, DirectExchange sagaExchange) { return BindingBuilder.bind(sagaRepliesQueue).to(sagaExchange).with(SAGA_REPLIES_RK); }
}
""",

    "catalog/src/main/java/com/edu/catalog/dto/CourseOfferResponse.java": """package com.edu.catalog.dto;
import java.math.BigDecimal;
public record CourseOfferResponse(Long courseId, String title, BigDecimal price) {}
""",

    "catalog/src/main/java/com/edu/catalog/dto/NotificationTemplateDto.java": """package com.edu.catalog.dto;
public record NotificationTemplateDto(Long courseId, String courseTitle, String messageTemplate) {}
""",

    "catalog/src/main/java/com/edu/catalog/domain/CourseEntity.java": """package com.edu.catalog.domain;

import jakarta.persistence.*;
import java.math.BigDecimal;

@Entity
@Table(name = "courses")
public class CourseEntity {
    @Id private Long courseId;
    @Column(nullable = false) private String title;
    @Column(nullable = false, precision = 12, scale = 2) private BigDecimal price;
    @Column(nullable = false) private Integer availableSeats;
    @Column(nullable = false) private Long teacherId;

    public CourseEntity() {}
    public CourseEntity(Long courseId, String title, BigDecimal price, Integer availableSeats, Long teacherId) {
        this.courseId = courseId; this.title = title; this.price = price; this.availableSeats = availableSeats; this.teacherId = teacherId;
    }
    public Long getCourseId() { return courseId; }
    public String getTitle() { return title; }
    public void setTitle(String title) { this.title = title; }
    public BigDecimal getPrice() { return price; }
    public void setPrice(BigDecimal price) { this.price = price; }
    public Integer getAvailableSeats() { return availableSeats; }
    public void setAvailableSeats(Integer availableSeats) { this.availableSeats = availableSeats; }
    public Long getTeacherId() { return teacherId; }
    public void setTeacherId(Long teacherId) { this.teacherId = teacherId; }
}
""",

    "catalog/src/main/java/com/edu/catalog/domain/SeatReservationEntity.java": """package com.edu.catalog.domain;

import jakarta.persistence.*;
import java.time.Instant;

@Entity
@Table(name = "seat_reservations")
public class SeatReservationEntity {
    @Id @Column(length = 64) private String reserveCommandId;
    @Column(length = 64, unique = true) private String releaseCommandId;
    @Column(nullable = false, length = 64) private String sagaId;
    @Column(nullable = false) private Long courseId;
    @Column(nullable = false) private Long userId;
    @Column(nullable = false) private String status;
    @Column(nullable = false) private Instant createdAt = Instant.now();
    private Instant releasedAt;

    public SeatReservationEntity() {}
    public SeatReservationEntity(String reserveCommandId, String sagaId, Long courseId, Long userId, String status) {
        this.reserveCommandId = reserveCommandId; this.sagaId = sagaId; this.courseId = courseId; this.userId = userId; this.status = status;
    }
    public String getReserveCommandId() { return reserveCommandId; }
    public String getReleaseCommandId() { return releaseCommandId; }
    public void setReleaseCommandId(String releaseCommandId) { this.releaseCommandId = releaseCommandId; }
    public String getSagaId() { return sagaId; }
    public Long getCourseId() { return courseId; }
    public Long getUserId() { return userId; }
    public String getStatus() { return status; }
    public void setStatus(String status) { this.status = status; }
    public Instant getCreatedAt() { return createdAt; }
    public Instant getReleasedAt() { return releasedAt; }
    public void setReleasedAt(Instant releasedAt) { this.releasedAt = releasedAt; }
}
""",

    "catalog/src/main/java/com/edu/catalog/repository/CourseRepository.java": """package com.edu.catalog.repository;

import com.edu.catalog.domain.CourseEntity;
import jakarta.persistence.LockModeType;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Lock;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;
import java.util.Optional;

public interface CourseRepository extends JpaRepository<CourseEntity, Long> {
    @Lock(LockModeType.PESSIMISTIC_WRITE)
    @Query("SELECT c FROM CourseEntity c WHERE c.courseId = :id")
    Optional<CourseEntity> findByIdForUpdate(@Param("id") Long id);
}
""",

    "catalog/src/main/java/com/edu/catalog/repository/SeatReservationRepository.java": """package com.edu.catalog.repository;

import com.edu.catalog.domain.SeatReservationEntity;
import org.springframework.data.jpa.repository.JpaRepository;
import java.util.Optional;

public interface SeatReservationRepository extends JpaRepository<SeatReservationEntity, String> {
    Optional<SeatReservationEntity> findByReleaseCommandId(String releaseCommandId);
    Optional<SeatReservationEntity> findBySagaId(String sagaId);
    long countByStatus(String status);
}
""",

    "catalog/src/main/java/com/edu/catalog/service/CatalogSeedService.java": """package com.edu.catalog.service;

import com.edu.catalog.domain.CourseEntity;
import com.edu.catalog.repository.CourseRepository;
import com.edu.catalog.repository.SeatReservationRepository;
import jakarta.annotation.PostConstruct;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import java.math.BigDecimal;

@Service
public class CatalogSeedService {
    private final CourseRepository courseRepository;
    private final SeatReservationRepository reservationRepository;

    public CatalogSeedService(CourseRepository courseRepository, SeatReservationRepository reservationRepository) {
        this.courseRepository = courseRepository; this.reservationRepository = reservationRepository;
    }

    @PostConstruct
    public void init() { if (courseRepository.count() == 0) seedDefaults(); }

    @Transactional
    public void resetAll() { reservationRepository.deleteAll(); courseRepository.deleteAll(); seedDefaults(); }

    @Transactional
    public void seedDefaults() {
        courseRepository.save(new CourseEntity(1L, "Spring Boot Microservices", new BigDecimal("12000.00"), 10, 201L));
        courseRepository.save(new CourseEntity(2L, "HighLoad Systems & Linux", new BigDecimal("18500.00"), 10, 202L));
        courseRepository.save(new CourseEntity(3L, "Reactive Programming in Java", new BigDecimal("15000.00"), 10, 201L));
        courseRepository.save(new CourseEntity(4L, "Sold Out Course", new BigDecimal("9900.00"), 0, 202L));
    }
}
""",

    "catalog/src/main/java/com/edu/catalog/service/CatalogSagaListener.java": """package com.edu.catalog.service;

import com.edu.catalog.config.RabbitConfig;
import com.edu.catalog.domain.CourseEntity;
import com.edu.catalog.domain.SeatReservationEntity;
import com.edu.catalog.repository.CourseRepository;
import com.edu.catalog.repository.SeatReservationRepository;
import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.rabbitmq.client.Channel;
import org.springframework.amqp.core.Message;
import org.springframework.amqp.core.MessageDeliveryMode;
import org.springframework.amqp.core.MessageProperties;
import org.springframework.amqp.rabbit.annotation.RabbitListener;
import org.springframework.amqp.rabbit.core.RabbitTemplate;
import org.springframework.stereotype.Service;
import org.springframework.transaction.PlatformTransactionManager;
import org.springframework.transaction.support.TransactionTemplate;
import java.nio.charset.StandardCharsets;
import java.time.Instant;
import java.util.LinkedHashMap;
import java.util.Map;
import java.util.Optional;
import java.util.concurrent.atomic.AtomicInteger;

@Service
public class CatalogSagaListener {
    private final CourseRepository courseRepository;
    private final SeatReservationRepository reservationRepository;
    private final RabbitTemplate rabbitTemplate;
    private final ObjectMapper objectMapper;
    private final TransactionTemplate txTemplate;

    private final AtomicInteger reserveCommandsProcessed = new AtomicInteger(0);
    private final AtomicInteger releaseCommandsProcessed = new AtomicInteger(0);
    private final AtomicInteger duplicateCommandsIgnored = new AtomicInteger(0);

    public CatalogSagaListener(CourseRepository courseRepository, SeatReservationRepository reservationRepository, RabbitTemplate rabbitTemplate, ObjectMapper objectMapper, PlatformTransactionManager txManager) {
        this.courseRepository = courseRepository; this.reservationRepository = reservationRepository;
        this.rabbitTemplate = rabbitTemplate; this.objectMapper = objectMapper;
        this.txTemplate = new TransactionTemplate(txManager);
    }

    public void resetCounters() { reserveCommandsProcessed.set(0); releaseCommandsProcessed.set(0); duplicateCommandsIgnored.set(0); }
    public Map<String, Object> counters() { return Map.of("reserveCommandsProcessed", reserveCommandsProcessed.get(), "releaseCommandsProcessed", releaseCommandsProcessed.get(), "duplicateCommandsIgnored", duplicateCommandsIgnored.get()); }

    @RabbitListener(queues = RabbitConfig.CATALOG_COMMANDS_QUEUE)
    public void onCommand(Message message, Channel channel) throws Exception {
        long tag = message.getMessageProperties().getDeliveryTag();
        try {
            JsonNode node = objectMapper.readTree(new String(message.getBody(), StandardCharsets.UTF_8));
            String commandType = node.path("commandType").asText("");
            String commandId = node.path("commandId").asText("");
            String sagaId = node.path("sagaId").asText("");
            Map<String, Object> reply;

            if ("ReserveSeatCommand".equals(commandType)) {
                long courseId = node.path("courseId").asLong();
                long userId = node.path("userId").asLong();
                reply = handleReserve(commandId, sagaId, courseId, userId);
            } else if ("ReleaseSeatCommand".equals(commandType)) {
                reply = handleRelease(commandId, node.path("originalReserveCommandId").asText(""), sagaId);
            } else {
                channel.basicAck(tag, false); return;
            }
            publishReply(reply);
            channel.basicAck(tag, false);
        } catch (Exception ex) {
            channel.basicNack(tag, false, false);
        }
    }

    private Map<String, Object> handleReserve(String commandId, String sagaId, long courseId, long userId) {
        return txTemplate.execute(status -> {
            Optional<SeatReservationEntity> existing = reservationRepository.findById(commandId);
            if (existing.isPresent()) {
                duplicateCommandsIgnored.incrementAndGet();
                SeatReservationEntity res = existing.get();
                boolean ok = !"FAILED".equals(res.getStatus());
                Map<String, Object> replay = buildReply(ok ? "SeatReservedReply" : "SeatReservationFailedReply", commandId, sagaId, ok, ok ? "Idempotent replay" : "No seats");
                courseRepository.findById(courseId).ifPresent(c -> replay.put("price", c.getPrice()));
                return replay;
            }
            Optional<CourseEntity> courseOpt = courseRepository.findByIdForUpdate(courseId);
            if (courseOpt.isEmpty() || courseOpt.get().getAvailableSeats() <= 0) {
                reservationRepository.save(new SeatReservationEntity(commandId, sagaId, courseId, userId, "FAILED"));
                reserveCommandsProcessed.incrementAndGet();
                return buildReply("SeatReservationFailedReply", commandId, sagaId, false, "No available seats");
            }
            CourseEntity course = courseOpt.get();
            course.setAvailableSeats(course.getAvailableSeats() - 1);
            courseRepository.save(course);
            reservationRepository.save(new SeatReservationEntity(commandId, sagaId, courseId, userId, "RESERVED"));
            reserveCommandsProcessed.incrementAndGet();
            Map<String, Object> reply = buildReply("SeatReservedReply", commandId, sagaId, true, "Seat reserved");
            reply.put("price", course.getPrice()); reply.put("remainingSeats", course.getAvailableSeats());
            return reply;
        });
    }

    private Map<String, Object> handleRelease(String releaseCommandId, String originalReserveCommandId, String sagaId) {
        return txTemplate.execute(status -> {
            Optional<SeatReservationEntity> alreadyReleased = reservationRepository.findByReleaseCommandId(releaseCommandId);
            if (alreadyReleased.isPresent()) { duplicateCommandsIgnored.incrementAndGet(); return buildReply("SeatReleasedReply", releaseCommandId, sagaId, true, "Idempotent replay"); }
            Optional<SeatReservationEntity> resOpt = !originalReserveCommandId.isBlank() ? reservationRepository.findById(originalReserveCommandId) : reservationRepository.findBySagaId(sagaId);
            if (resOpt.isPresent()) {
                SeatReservationEntity res = resOpt.get();
                if ("RESERVED".equals(res.getStatus())) {
                    courseRepository.findByIdForUpdate(res.getCourseId()).ifPresent(c -> { c.setAvailableSeats(c.getAvailableSeats() + 1); courseRepository.save(c); });
                    res.setStatus("RELEASED"); res.setReleaseCommandId(releaseCommandId); res.setReleasedAt(Instant.now());
                    reservationRepository.save(res); releaseCommandsProcessed.incrementAndGet();
                } else if ("RELEASED".equals(res.getStatus())) { duplicateCommandsIgnored.incrementAndGet(); }
            }
            return buildReply("SeatReleasedReply", releaseCommandId, sagaId, true, "Seat released");
        });
    }

    private Map<String, Object> buildReply(String replyType, String commandId, String sagaId, boolean success, String detail) {
        Map<String, Object> map = new LinkedHashMap<>();
        map.put("replyType", replyType); map.put("commandId", commandId); map.put("sagaId", sagaId); map.put("success", success); map.put("detail", detail); map.put("timestamp", Instant.now().toString());
        return map;
    }

    private void publishReply(Map<String, Object> reply) throws Exception {
        byte[] bytes = objectMapper.writeValueAsBytes(reply);
        MessageProperties props = new MessageProperties();
        props.setDeliveryMode(MessageDeliveryMode.PERSISTENT); props.setContentType(MessageProperties.CONTENT_TYPE_JSON);
        rabbitTemplate.send(RabbitConfig.SAGA_EXCHANGE, RabbitConfig.SAGA_REPLIES_RK, new Message(bytes, props));
    }
}
""",

    "catalog/src/main/java/com/edu/catalog/controller/CatalogController.java": """package com.edu.catalog.controller;

import com.edu.catalog.domain.CourseEntity;
import com.edu.catalog.dto.CourseOfferResponse;
import com.edu.catalog.dto.NotificationTemplateDto;
import com.edu.catalog.repository.CourseRepository;
import com.edu.catalog.repository.SeatReservationRepository;
import com.edu.catalog.security.AuthPrincipal;
import com.edu.catalog.security.JwtAuthFilter;
import com.edu.catalog.service.CatalogSagaListener;
import com.edu.catalog.service.CatalogSeedService;
import jakarta.servlet.http.HttpServletRequest;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.bind.annotation.*;
import java.math.BigDecimal;
import java.util.LinkedHashMap;
import java.util.Map;
import java.util.concurrent.atomic.AtomicInteger;
import java.util.concurrent.atomic.AtomicLong;
import java.util.concurrent.atomic.AtomicReference;

@RestController
@RequestMapping("/api")
public class CatalogController {
    private final CourseRepository courseRepository;
    private final SeatReservationRepository reservationRepository;
    private final CatalogSeedService seedService;
    private final CatalogSagaListener sagaListener;

    private final AtomicInteger requestCounter = new AtomicInteger(0);
    private final AtomicInteger forcedStatus = new AtomicInteger(0);
    private final AtomicInteger failFirstNRequests = new AtomicInteger(0);
    private final AtomicLong forcedDelayMs = new AtomicLong(0);
    private final AtomicReference<String> lastReceivedApiVersion = new AtomicReference<>("");

    public CatalogController(CourseRepository courseRepository, SeatReservationRepository reservationRepository, CatalogSeedService seedService, CatalogSagaListener sagaListener) {
        this.courseRepository = courseRepository; this.reservationRepository = reservationRepository; this.seedService = seedService; this.sagaListener = sagaListener;
    }

    public record UpdateCourseRequest(String title, BigDecimal price, Integer availableSeats) {}
    public record CreateCourseRequest(Long courseId, String title, BigDecimal price, Integer availableSeats, Long teacherId) {}

    @GetMapping("/courses/{id}/offer")
    public ResponseEntity<?> getOffer(@PathVariable Long id, @RequestParam(defaultValue = "0") long delayMs, @RequestParam(defaultValue = "0") int statusOverride, @RequestHeader(defaultValue = "1.0") String apiVersion) throws InterruptedException {
        lastReceivedApiVersion.set(apiVersion);
        int currentAttempt = requestCounter.incrementAndGet();
        if ((delayMs > 0 ? delayMs : forcedDelayMs.get()) > 0) Thread.sleep(delayMs > 0 ? delayMs : forcedDelayMs.get());
        if (failFirstNRequests.get() > 0 && currentAttempt <= failFirstNRequests.get()) return ResponseEntity.status(HttpStatus.SERVICE_UNAVAILABLE).body(Map.of("code", "SIMULATED_503"));
        int effectiveStatus = statusOverride > 0 ? statusOverride : forcedStatus.get();
        if (effectiveStatus > 0) return ResponseEntity.status(effectiveStatus).body(Map.of("code", "CATALOG_FORCED_" + effectiveStatus));
        CourseEntity course = courseRepository.findById(id).orElse(null);
        if (course == null) return ResponseEntity.status(HttpStatus.NOT_FOUND).body(Map.of("code", "COURSE_NOT_FOUND"));
        return ResponseEntity.ok().header("X-Catalog-Received-Api-Version", apiVersion).body(new CourseOfferResponse(course.getCourseId(), course.getTitle(), course.getPrice()));
    }

    @GetMapping("/courses/{id}/notification-template")
    public ResponseEntity<?> getNotificationTemplate(@PathVariable Long id, @RequestHeader(defaultValue = "1.0") String apiVersion) {
        lastReceivedApiVersion.set(apiVersion);
        CourseEntity course = courseRepository.findById(id).orElse(null);
        if (course == null) return ResponseEntity.status(HttpStatus.NOT_FOUND).body(Map.of("code", "COURSE_NOT_FOUND"));
        return ResponseEntity.ok().header("X-Catalog-Received-Api-Version", apiVersion).body(new NotificationTemplateDto(course.getCourseId(), course.getTitle(), "Вы записаны на курс: " + course.getTitle()));
    }

    @PutMapping("/courses/{courseId}")
    @Transactional
    public ResponseEntity<?> updateCourse(@PathVariable Long courseId, @RequestBody UpdateCourseRequest req, HttpServletRequest request) {
        AuthPrincipal principal = (AuthPrincipal) request.getAttribute(JwtAuthFilter.PRINCIPAL_ATTR);
        if (principal == null) return ResponseEntity.status(HttpStatus.UNAUTHORIZED).body(Map.of("code", "UNAUTHORIZED"));
        CourseEntity course = courseRepository.findById(courseId).orElse(null);
        if (course == null) return ResponseEntity.status(HttpStatus.NOT_FOUND).body(Map.of("code", "COURSE_NOT_FOUND"));
        if (!principal.isAdmin()) {
            if (principal.isTeacher()) {
                if (!course.getTeacherId().equals(principal.userId())) return ResponseEntity.status(HttpStatus.FORBIDDEN).body(Map.of("code", "FORBIDDEN_NOT_COURSE_OWNER"));
            } else return ResponseEntity.status(HttpStatus.FORBIDDEN).body(Map.of("code", "FORBIDDEN_ROLE"));
        }
        if (req.title() != null && !req.title().isBlank()) course.setTitle(req.title());
        if (req.price() != null) course.setPrice(req.price());
        if (req.availableSeats() != null) course.setAvailableSeats(req.availableSeats());
        courseRepository.save(course);
        return ResponseEntity.ok(Map.of("courseId", course.getCourseId(), "title", course.getTitle(), "price", course.getPrice(), "availableSeats", course.getAvailableSeats(), "teacherId", course.getTeacherId()));
    }

    @PostMapping("/courses")
    @Transactional
    public ResponseEntity<?> createCourse(@RequestBody CreateCourseRequest req, HttpServletRequest request) {
        AuthPrincipal principal = (AuthPrincipal) request.getAttribute(JwtAuthFilter.PRINCIPAL_ATTR);
        if (principal == null) return ResponseEntity.status(HttpStatus.UNAUTHORIZED).body(Map.of("code", "UNAUTHORIZED"));
        if (!principal.isAdmin()) return ResponseEntity.status(HttpStatus.FORBIDDEN).body(Map.of("code", "FORBIDDEN_ADMIN_ONLY"));
        CourseEntity saved = courseRepository.save(new CourseEntity(req.courseId(), req.title(), req.price() != null ? req.price() : new BigDecimal("10000.00"), req.availableSeats() != null ? req.availableSeats() : 10, req.teacherId() != null ? req.teacherId() : 201L));
        return ResponseEntity.status(HttpStatus.CREATED).body(saved);
    }

    @PostMapping("/simulation/config")
    public Map<String, Object> configureSimulation(@RequestParam(defaultValue = "0") int forcedStatus, @RequestParam(defaultValue = "0") int failFirstN, @RequestParam(defaultValue = "0") long forcedDelayMs, @RequestParam(defaultValue = "true") boolean resetCounter) {
        this.forcedStatus.set(forcedStatus); this.failFirstNRequests.set(failFirstN); this.forcedDelayMs.set(forcedDelayMs);
        if (resetCounter) this.requestCounter.set(0);
        return getSimulationStats();
    }

    @GetMapping("/simulation/stats")
    public Map<String, Object> getSimulationStats() {
        return Map.of("requestCount", requestCounter.get(), "forcedStatus", forcedStatus.get(), "failFirstNRequests", failFirstNRequests.get(), "forcedDelayMs", forcedDelayMs.get(), "lastReceivedApiVersion", lastReceivedApiVersion.get());
    }

    @PostMapping("/debug/reset-db")
    public Map<String, Object> resetDb() {
        forcedStatus.set(0); failFirstNRequests.set(0); forcedDelayMs.set(0); requestCounter.set(0); lastReceivedApiVersion.set("");
        sagaListener.resetCounters(); seedService.resetAll();
        return getDebugStats();
    }

    @GetMapping("/debug/stats")
    public Map<String, Object> getDebugStats() {
        Map<String, Object> res = new LinkedHashMap<>();
        res.put("forcedStatus", forcedStatus.get()); res.put("forcedDelayMs", forcedDelayMs.get()); res.put("requestCount", requestCounter.get()); res.put("lastReceivedApiVersion", lastReceivedApiVersion.get());
        res.put("courses", courseRepository.findAll()); res.put("reservationsReserved", reservationRepository.countByStatus("RESERVED")); res.put("reservationsReleased", reservationRepository.countByStatus("RELEASED")); res.put("reservationsFailed", reservationRepository.countByStatus("FAILED"));
        res.putAll(sagaListener.counters());
        return res;
    }
}
""",

    # =========================================================================
    # PAYMENT SERVICE
    # =========================================================================
    "payment-service/Dockerfile": """# syntax=docker/dockerfile:1
FROM maven:3.9-eclipse-temurin-17-alpine AS builder
WORKDIR /app
COPY pom.xml .
COPY src src
RUN --mount=type=cache,target=/root/.m2 mvn clean package -DskipTests
FROM eclipse-temurin:17-jre-alpine
WORKDIR /app
RUN addgroup -S appgroup && adduser -S appuser -G appgroup
USER appuser
COPY --from=builder /app/target/*.jar app.jar
ENTRYPOINT ["java", "-jar", "app.jar"]
""",

    "payment-service/pom.xml": """<?xml version="1.0" encoding="UTF-8"?>
<project xmlns="http://maven.apache.org/POM/4.0.0" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" xsi:schemaLocation="http://maven.apache.org/POM/4.0.0 https://maven.apache.org/xsd/maven-4.0.0.xsd">
    <modelVersion>4.0.0</modelVersion>
    <parent><groupId>org.springframework.boot</groupId><artifactId>spring-boot-starter-parent</artifactId><version>3.2.5</version><relativePath/></parent>
    <groupId>com.edu</groupId><artifactId>payment-service</artifactId><version>0.0.1-SNAPSHOT</version>
    <properties><java.version>17</java.version></properties>
    <dependencies>
        <dependency><groupId>org.springframework.boot</groupId><artifactId>spring-boot-starter-web</artifactId></dependency>
        <dependency><groupId>org.springframework.boot</groupId><artifactId>spring-boot-starter-data-jpa</artifactId></dependency>
        <dependency><groupId>org.postgresql</groupId><artifactId>postgresql</artifactId><scope>runtime</scope></dependency>
        <dependency><groupId>org.springframework.boot</groupId><artifactId>spring-boot-starter-amqp</artifactId></dependency>
        <dependency><groupId>org.springframework.boot</groupId><artifactId>spring-boot-starter-actuator</artifactId></dependency>
        <dependency><groupId>io.jsonwebtoken</groupId><artifactId>jjwt-api</artifactId><version>0.12.5</version></dependency>
        <dependency><groupId>io.jsonwebtoken</groupId><artifactId>jjwt-impl</artifactId><version>0.12.5</version><scope>runtime</scope></dependency>
        <dependency><groupId>io.jsonwebtoken</groupId><artifactId>jjwt-jackson</artifactId><version>0.12.5</version><scope>runtime</scope></dependency>
    </dependencies>
    <build><plugins><plugin><groupId>org.springframework.boot</groupId><artifactId>spring-boot-maven-plugin</artifactId></plugin></plugins></build>
</project>
""",

    "payment-service/src/main/resources/application.yml": """server:
  port: ${SERVER_PORT:8085}
  shutdown: graceful
spring:
  application:
    name: payment-service
  lifecycle:
    timeout-per-shutdown-phase: 15s
  datasource:
    url: ${SPRING_DATASOURCE_URL:jdbc:postgresql://localhost:5437/payment_db}
    username: ${SPRING_DATASOURCE_USERNAME:postgres}
    password: ${SPRING_DATASOURCE_PASSWORD:postgres}
  jpa:
    hibernate:
      ddl-auto: update
    open-in-view: false
  rabbitmq:
    host: ${SPRING_RABBITMQ_HOST:localhost}
    port: 5672
    username: guest
    password: guest
    listener:
      simple:
        acknowledge-mode: manual
jwt:
  secret: ${JWT_SECRET:edu-platform-lab5-super-secret-jwt-key-2026-hs256}
  issuer: ${JWT_ISSUER:edu-platform-auth}
  audience: ${JWT_AUDIENCE:edu-platform-api}
management:
  endpoints:
    web:
      exposure:
        include: health,info
""",

    "payment-service/src/main/java/com/edu/payment/PaymentApplication.java": """package com.edu.payment;
import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
@SpringBootApplication
public class PaymentApplication { public static void main(String[] args) { SpringApplication.run(PaymentApplication.class, args); } }
""",

    "payment-service/src/main/java/com/edu/payment/security/AuthPrincipal.java": """package com.edu.payment.security;
public record AuthPrincipal(Long userId, String role) {
    public boolean isAdmin() { return "ADMIN".equalsIgnoreCase(role); }
    public boolean isTeacher() { return "TEACHER".equalsIgnoreCase(role); }
    public boolean isStudent() { return "STUDENT".equalsIgnoreCase(role); }
}
""",

    "payment-service/src/main/java/com/edu/payment/security/JwtService.java": """package com.edu.payment.security;
import io.jsonwebtoken.Claims;
import io.jsonwebtoken.Jwts;
import io.jsonwebtoken.security.Keys;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;
import javax.crypto.SecretKey;
import java.nio.charset.StandardCharsets;
@Service
public class JwtService {
    private final SecretKey secretKey;
    private final String expectedIssuer, expectedAudience;
    public JwtService(@Value("${jwt.secret}") String secret, @Value("${jwt.issuer}") String iss, @Value("${jwt.audience}") String aud) {
        this.secretKey = Keys.hmacShaKeyFor(secret.getBytes(StandardCharsets.UTF_8)); this.expectedIssuer = iss; this.expectedAudience = aud;
    }
    public AuthPrincipal validateAndParse(String token) {
        Claims claims = Jwts.parser().verifyWith(secretKey).requireIssuer(expectedIssuer).requireAudience(expectedAudience).build().parseSignedClaims(token).getPayload();
        Number uid = claims.get("userId", Number.class);
        return new AuthPrincipal(uid != null ? uid.longValue() : Long.parseLong(claims.getSubject()), claims.get("role", String.class).toUpperCase());
    }
}
""",

    "payment-service/src/main/java/com/edu/payment/security/JwtAuthFilter.java": """package com.edu.payment.security;
import com.fasterxml.jackson.databind.ObjectMapper;
import jakarta.servlet.FilterChain;
import jakarta.servlet.ServletException;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import org.springframework.http.HttpStatus;
import org.springframework.http.MediaType;
import org.springframework.stereotype.Component;
import org.springframework.web.filter.OncePerRequestFilter;
import java.io.IOException;
import java.util.Map;
@Component
public class JwtAuthFilter extends OncePerRequestFilter {
    private final JwtService jwtService; private final ObjectMapper objectMapper;
    public JwtAuthFilter(JwtService jwtService, ObjectMapper objectMapper) { this.jwtService = jwtService; this.objectMapper = objectMapper; }
    @Override protected boolean shouldNotFilter(HttpServletRequest request) { return request.getRequestURI().startsWith("/api/debug") || request.getRequestURI().startsWith("/actuator"); }
    @Override protected void doFilterInternal(HttpServletRequest req, HttpServletResponse res, FilterChain chain) throws ServletException, IOException {
        String auth = req.getHeader("Authorization");
        if (auth == null || !auth.startsWith("Bearer ")) { res.setStatus(401); objectMapper.writeValue(res.getWriter(), Map.of("code", "UNAUTHORIZED")); return; }
        try { jwtService.validateAndParse(auth.substring(7).trim()); } catch (Exception e) { res.setStatus(401); objectMapper.writeValue(res.getWriter(), Map.of("code", "INVALID_JWT")); return; }
        chain.doFilter(req, res);
    }
}
""",

    "payment-service/src/main/java/com/edu/payment/config/RabbitConfig.java": """package com.edu.payment.config;
import org.springframework.amqp.core.*;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
@Configuration
public class RabbitConfig {
    public static final String SAGA_EXCHANGE = "edu.saga.exchange";
    public static final String PAYMENT_COMMANDS_QUEUE = "payment.commands.queue";
    public static final String PAYMENT_COMMANDS_RK = "payment.command";
    public static final String SAGA_REPLIES_QUEUE = "saga.replies.queue";
    public static final String SAGA_REPLIES_RK = "saga.reply";
    @Bean public DirectExchange sagaExchange() { return ExchangeBuilder.directExchange(SAGA_EXCHANGE).durable(true).build(); }
    @Bean public Queue paymentCommandsQueue() { return QueueBuilder.durable(PAYMENT_COMMANDS_QUEUE).build(); }
    @Bean public Queue sagaRepliesQueue() { return QueueBuilder.durable(SAGA_REPLIES_QUEUE).build(); }
    @Bean public Binding paymentCommandsBinding(Queue paymentCommandsQueue, DirectExchange sagaExchange) { return BindingBuilder.bind(paymentCommandsQueue).to(sagaExchange).with(PAYMENT_COMMANDS_RK); }
    @Bean public Binding sagaRepliesBinding(Queue sagaRepliesQueue, DirectExchange sagaExchange) { return BindingBuilder.bind(sagaRepliesQueue).to(sagaExchange).with(SAGA_REPLIES_RK); }
}
""",

    "payment-service/src/main/java/com/edu/payment/domain/PaymentTransactionEntity.java": """package com.edu.payment.domain;
import jakarta.persistence.*;
import java.math.BigDecimal;
import java.time.Instant;
@Entity @Table(name = "payment_transactions")
public class PaymentTransactionEntity {
    @Id @Column(length = 64) private String debitCommandId;
    @Column(length = 64, unique = true) private String refundCommandId;
    @Column(nullable = false, length = 64) private String sagaId;
    @Column(nullable = false) private Long userId;
    @Column(nullable = false, precision = 12, scale = 2) private BigDecimal amount;
    @Column(nullable = false) private String status;
    @Column(nullable = false) private Instant createdAt = Instant.now();
    private Instant refundedAt;
    public PaymentTransactionEntity() {}
    public PaymentTransactionEntity(String debitCommandId, String sagaId, Long userId, BigDecimal amount, String status) {
        this.debitCommandId = debitCommandId; this.sagaId = sagaId; this.userId = userId; this.amount = amount; this.status = status;
    }
    public String getDebitCommandId() { return debitCommandId; }
    public String getRefundCommandId() { return refundCommandId; }
    public void setRefundCommandId(String refundCommandId) { this.refundCommandId = refundCommandId; }
    public String getSagaId() { return sagaId; }
    public Long getUserId() { return userId; }
    public BigDecimal getAmount() { return amount; }
    public String getStatus() { return status; }
    public void setStatus(String status) { this.status = status; }
    public Instant getCreatedAt() { return createdAt; }
    public Instant getRefundedAt() { return refundedAt; }
    public void setRefundedAt(Instant refundedAt) { this.refundedAt = refundedAt; }
}
""",

    "payment-service/src/main/java/com/edu/payment/repository/PaymentTransactionRepository.java": """package com.edu.payment.repository;
import com.edu.payment.domain.PaymentTransactionEntity;
import org.springframework.data.jpa.repository.JpaRepository;
import java.util.Optional;
public interface PaymentTransactionRepository extends JpaRepository<PaymentTransactionEntity, String> {
    Optional<PaymentTransactionEntity> findByRefundCommandId(String refundCommandId);
    Optional<PaymentTransactionEntity> findBySagaId(String sagaId);
    long countByStatus(String status);
}
""",

    "payment-service/src/main/java/com/edu/payment/service/PaymentSagaListener.java": """package com.edu.payment.service;

import com.edu.payment.config.RabbitConfig;
import com.edu.payment.domain.PaymentTransactionEntity;
import com.edu.payment.repository.PaymentTransactionRepository;
import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.rabbitmq.client.Channel;
import org.springframework.amqp.core.Message;
import org.springframework.amqp.core.MessageDeliveryMode;
import org.springframework.amqp.core.MessageProperties;
import org.springframework.amqp.rabbit.annotation.RabbitListener;
import org.springframework.amqp.rabbit.core.RabbitTemplate;
import org.springframework.dao.DataIntegrityViolationException;
import org.springframework.stereotype.Service;
import org.springframework.transaction.PlatformTransactionManager;
import org.springframework.transaction.support.TransactionTemplate;
import java.math.BigDecimal;
import java.nio.charset.StandardCharsets;
import java.time.Instant;
import java.util.LinkedHashMap;
import java.util.Map;
import java.util.Optional;
import java.util.concurrent.atomic.AtomicBoolean;
import java.util.concurrent.atomic.AtomicInteger;
import java.util.concurrent.atomic.AtomicLong;
import java.util.concurrent.atomic.AtomicReference;

@Service
public class PaymentSagaListener {
    private final PaymentTransactionRepository paymentRepository;
    private final RabbitTemplate rabbitTemplate;
    private final ObjectMapper objectMapper;
    private final TransactionTemplate txTemplate;
    private final AtomicReference<String> defaultMode = new AtomicReference<>("SUCCESS");
    private final AtomicLong defaultDelayMs = new AtomicLong(4000L);
    private final AtomicBoolean refundEnabled = new AtomicBoolean(true);
    private final AtomicInteger debitProcessedCount = new AtomicInteger(0);
    private final AtomicInteger refundProcessedCount = new AtomicInteger(0);
    private final AtomicInteger refundFailedCount = new AtomicInteger(0);
    private final AtomicInteger duplicateCommandsIgnored = new AtomicInteger(0);

    public PaymentSagaListener(PaymentTransactionRepository paymentRepository, RabbitTemplate rabbitTemplate, ObjectMapper objectMapper, PlatformTransactionManager txManager) {
        this.paymentRepository = paymentRepository; this.rabbitTemplate = rabbitTemplate; this.objectMapper = objectMapper; this.txTemplate = new TransactionTemplate(txManager);
    }

    public void configure(String mode, Long delayMs, Boolean refundEnabled) {
        if (mode != null && !mode.isBlank()) this.defaultMode.set(mode.toUpperCase());
        if (delayMs != null) this.defaultDelayMs.set(delayMs);
        if (refundEnabled != null) this.refundEnabled.set(refundEnabled);
    }

    public void resetAll() { defaultMode.set("SUCCESS"); defaultDelayMs.set(4000L); refundEnabled.set(true); debitProcessedCount.set(0); refundProcessedCount.set(0); refundFailedCount.set(0); duplicateCommandsIgnored.set(0); }

    public Map<String, Object> state() {
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("defaultMode", defaultMode.get()); m.put("defaultDelayMs", defaultDelayMs.get()); m.put("refundEnabled", refundEnabled.get());
        m.put("debitProcessedCount", debitProcessedCount.get()); m.put("refundProcessedCount", refundProcessedCount.get()); m.put("refundFailedCount", refundFailedCount.get()); m.put("duplicateCommandsIgnored", duplicateCommandsIgnored.get());
        return m;
    }

    @RabbitListener(queues = RabbitConfig.PAYMENT_COMMANDS_QUEUE)
    public void onCommand(Message message, Channel channel) throws Exception {
        long tag = message.getMessageProperties().getDeliveryTag();
        try {
            JsonNode node = objectMapper.readTree(new String(message.getBody(), StandardCharsets.UTF_8));
            String commandType = node.path("commandType").asText("");
            String commandId = node.path("commandId").asText("");
            String sagaId = node.path("sagaId").asText("");
            Map<String, Object> reply;

            if ("DebitPaymentCommand".equals(commandType)) {
                long userId = node.path("userId").asLong();
                BigDecimal amount = node.has("amount") && !node.get("amount").isNull() ? new BigDecimal(node.path("amount").asText("12000.00")) : new BigDecimal("12000.00");
                String mode = node.path("paymentMode").asText("");
                if (mode.isBlank()) mode = defaultMode.get();
                long delayMs = node.has("paymentDelayMs") && !node.get("paymentDelayMs").isNull() ? node.path("paymentDelayMs").asLong(defaultDelayMs.get()) : defaultDelayMs.get();
                reply = handleDebit(commandId, sagaId, userId, amount, mode.toUpperCase(), delayMs);
            } else if ("RefundPaymentCommand".equals(commandType)) {
                reply = handleRefund(commandId, node.path("originalDebitCommandId").asText(""), sagaId, node.path("attempt").asInt(1));
            } else {
                channel.basicAck(tag, false); return;
            }
            publishReply(reply); channel.basicAck(tag, false);
        } catch (Exception ex) { channel.basicNack(tag, false, false); }
    }

    private Map<String, Object> handleDebit(String commandId, String sagaId, long userId, BigDecimal amount, String mode, long delayMs) throws InterruptedException {
        Optional<PaymentTransactionEntity> existingBefore = paymentRepository.findById(commandId);
        if (existingBefore.isPresent()) {
            duplicateCommandsIgnored.incrementAndGet();
            boolean ok = !"DECLINED".equals(existingBefore.get().getStatus());
            return buildReply(ok ? "PaymentSucceededReply" : "PaymentDeclinedReply", commandId, sagaId, ok, 1, "Idempotent replay");
        }
        if ("DELAYED".equals(mode) && delayMs > 0) Thread.sleep(delayMs);
        try {
            return txTemplate.execute(status -> {
                Optional<PaymentTransactionEntity> existing = paymentRepository.findById(commandId);
                if (existing.isPresent()) {
                    duplicateCommandsIgnored.incrementAndGet();
                    boolean ok = !"DECLINED".equals(existing.get().getStatus());
                    return buildReply(ok ? "PaymentSucceededReply" : "PaymentDeclinedReply", commandId, sagaId, ok, 1, "Idempotent replay");
                }
                if ("DECLINED".equals(mode)) {
                    paymentRepository.saveAndFlush(new PaymentTransactionEntity(commandId, sagaId, userId, amount, "DECLINED"));
                    debitProcessedCount.incrementAndGet();
                    return buildReply("PaymentDeclinedReply", commandId, sagaId, false, 1, "Payment declined");
                }
                paymentRepository.saveAndFlush(new PaymentTransactionEntity(commandId, sagaId, userId, amount, "PAID"));
                debitProcessedCount.incrementAndGet();
                return buildReply("PaymentSucceededReply", commandId, sagaId, true, 1, "Payment succeeded");
            });
        } catch (DataIntegrityViolationException ex) {
            duplicateCommandsIgnored.incrementAndGet();
            boolean ok = !"DECLINED".equals(paymentRepository.findById(commandId).orElseThrow().getStatus());
            return buildReply(ok ? "PaymentSucceededReply" : "PaymentDeclinedReply", commandId, sagaId, ok, 1, "Idempotent replay after race");
        }
    }

    private Map<String, Object> handleRefund(String refundCommandId, String originalDebitCommandId, String sagaId, int attempt) {
        return txTemplate.execute(status -> {
            Optional<PaymentTransactionEntity> alreadyRefunded = paymentRepository.findByRefundCommandId(refundCommandId);
            if (alreadyRefunded.isPresent()) { duplicateCommandsIgnored.incrementAndGet(); return buildReply("PaymentRefundedReply", refundCommandId, sagaId, true, attempt, "Idempotent replay"); }
            if (!refundEnabled.get()) { refundFailedCount.incrementAndGet(); return buildReply("PaymentRefundFailedReply", refundCommandId, sagaId, false, attempt, "Refund disabled"); }
            Optional<PaymentTransactionEntity> txOpt = !originalDebitCommandId.isBlank() ? paymentRepository.findById(originalDebitCommandId) : paymentRepository.findBySagaId(sagaId);
            if (txOpt.isPresent()) {
                PaymentTransactionEntity tx = txOpt.get();
                if ("PAID".equals(tx.getStatus())) { tx.setStatus("REFUNDED"); tx.setRefundCommandId(refundCommandId); tx.setRefundedAt(Instant.now()); paymentRepository.save(tx); refundProcessedCount.incrementAndGet(); }
                else if ("REFUNDED".equals(tx.getStatus())) { duplicateCommandsIgnored.incrementAndGet(); }
            }
            return buildReply("PaymentRefundedReply", refundCommandId, sagaId, true, attempt, "Payment refunded");
        });
    }

    private Map<String, Object> buildReply(String replyType, String commandId, String sagaId, boolean success, int attempt, String detail) {
        Map<String, Object> map = new LinkedHashMap<>();
        map.put("replyType", replyType); map.put("commandId", commandId); map.put("sagaId", sagaId); map.put("success", success); map.put("attempt", attempt); map.put("detail", detail); map.put("timestamp", Instant.now().toString());
        return map;
    }

    private void publishReply(Map<String, Object> reply) throws Exception {
        byte[] bytes = objectMapper.writeValueAsBytes(reply);
        MessageProperties props = new MessageProperties(); props.setDeliveryMode(MessageDeliveryMode.PERSISTENT); props.setContentType(MessageProperties.CONTENT_TYPE_JSON);
        rabbitTemplate.send(RabbitConfig.SAGA_EXCHANGE, RabbitConfig.SAGA_REPLIES_RK, new Message(bytes, props));
    }
}
""",

    "payment-service/src/main/java/com/edu/payment/controller/PaymentController.java": """package com.edu.payment.controller;
import com.edu.payment.repository.PaymentTransactionRepository;
import com.edu.payment.service.PaymentSagaListener;
import org.springframework.web.bind.annotation.*;
import java.util.LinkedHashMap;
import java.util.Map;
@RestController
@RequestMapping("/api")
public class PaymentController {
    private final PaymentTransactionRepository paymentRepository;
    private final PaymentSagaListener sagaListener;
    public PaymentController(PaymentTransactionRepository paymentRepository, PaymentSagaListener sagaListener) { this.paymentRepository = paymentRepository; this.sagaListener = sagaListener; }
    @GetMapping("/payments") public Map<String, Object> listPayments() { return Map.of("payments", paymentRepository.findAll()); }
    @PostMapping("/debug/config") public Map<String, Object> configure(@RequestParam(required = false) String mode, @RequestParam(required = false) Long delayMs, @RequestParam(required = false) Boolean refundEnabled) { sagaListener.configure(mode, delayMs, refundEnabled); return stats(); }
    @PostMapping("/debug/reset-db") public Map<String, Object> resetDb() { paymentRepository.deleteAll(); sagaListener.resetAll(); return stats(); }
    @GetMapping("/debug/stats") public Map<String, Object> stats() {
        Map<String, Object> res = new LinkedHashMap<>(sagaListener.state());
        res.put("totalTransactions", paymentRepository.count()); res.put("paidCount", paymentRepository.countByStatus("PAID")); res.put("declinedCount", paymentRepository.countByStatus("DECLINED")); res.put("refundedCount", paymentRepository.countByStatus("REFUNDED")); res.put("transactions", paymentRepository.findAll());
        return res;
    }
}
""",

    # =========================================================================
    # NOTIFICATION SERVICE (Variant 4)
    # =========================================================================
    "notification-service/Dockerfile": """# syntax=docker/dockerfile:1
FROM maven:3.9-eclipse-temurin-17-alpine AS builder
WORKDIR /app
COPY pom.xml .
COPY src src
RUN --mount=type=cache,target=/root/.m2 mvn clean package -DskipTests
FROM eclipse-temurin:17-jre-alpine
WORKDIR /app
RUN addgroup -S appgroup && adduser -S appuser -G appgroup
USER appuser
COPY --from=builder /app/target/*.jar app.jar
ENTRYPOINT ["java", "-jar", "app.jar"]
""",

    "notification-service/pom.xml": """<?xml version="1.0" encoding="UTF-8"?>
<project xmlns="http://maven.apache.org/POM/4.0.0" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" xsi:schemaLocation="http://maven.apache.org/POM/4.0.0 https://maven.apache.org/xsd/maven-4.0.0.xsd">
    <modelVersion>4.0.0</modelVersion>
    <parent><groupId>org.springframework.boot</groupId><artifactId>spring-boot-starter-parent</artifactId><version>3.2.5</version><relativePath/></parent>
    <groupId>com.edu</groupId><artifactId>notification-service</artifactId><version>0.0.1-SNAPSHOT</version>
    <properties><java.version>17</java.version></properties>
    <dependencies>
        <dependency><groupId>org.springframework.boot</groupId><artifactId>spring-boot-starter-web</artifactId></dependency>
        <dependency><groupId>org.springframework.boot</groupId><artifactId>spring-boot-starter-data-jpa</artifactId></dependency>
        <dependency><groupId>org.postgresql</groupId><artifactId>postgresql</artifactId><scope>runtime</scope></dependency>
        <dependency><groupId>org.springframework.boot</groupId><artifactId>spring-boot-starter-amqp</artifactId></dependency>
        <dependency><groupId>org.springframework.boot</groupId><artifactId>spring-boot-starter-validation</artifactId></dependency>
        <dependency><groupId>org.springframework.boot</groupId><artifactId>spring-boot-starter-actuator</artifactId></dependency>
        <dependency><groupId>io.jsonwebtoken</groupId><artifactId>jjwt-api</artifactId><version>0.12.5</version></dependency>
        <dependency><groupId>io.jsonwebtoken</groupId><artifactId>jjwt-impl</artifactId><version>0.12.5</version><scope>runtime</scope></dependency>
        <dependency><groupId>io.jsonwebtoken</groupId><artifactId>jjwt-jackson</artifactId><version>0.12.5</version><scope>runtime</scope></dependency>
    </dependencies>
    <build><plugins><plugin><groupId>org.springframework.boot</groupId><artifactId>spring-boot-maven-plugin</artifactId></plugin></plugins></build>
</project>
""",

    "notification-service/src/main/resources/application.yml": """server:
  port: ${SERVER_PORT:8083}
  shutdown: graceful
spring:
  application:
    name: notification-service
  lifecycle:
    timeout-per-shutdown-phase: 15s
  datasource:
    url: ${SPRING_DATASOURCE_URL:jdbc:postgresql://localhost:5435/notification_db}
    username: ${SPRING_DATASOURCE_USERNAME:postgres}
    password: ${SPRING_DATASOURCE_PASSWORD:postgres}
  jpa:
    hibernate:
      ddl-auto: update
    open-in-view: false
  rabbitmq:
    host: ${SPRING_RABBITMQ_HOST:localhost}
    port: 5672
    username: guest
    password: guest
    listener:
      simple:
        acknowledge-mode: manual
jwt:
  secret: ${JWT_SECRET:edu-platform-lab5-super-secret-jwt-key-2026-hs256}
  issuer: ${JWT_ISSUER:edu-platform-auth}
  audience: ${JWT_AUDIENCE:edu-platform-api}
management:
  endpoints:
    web:
      exposure:
        include: health,info
""",

    "notification-service/src/main/java/com/edu/notification/NotificationApplication.java": """package com.edu.notification;
import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
@SpringBootApplication
public class NotificationApplication { public static void main(String[] args) { SpringApplication.run(NotificationApplication.class, args); } }
""",

    "notification-service/src/main/java/com/edu/notification/security/AuthPrincipal.java": """package com.edu.notification.security;
public record AuthPrincipal(Long userId, String role) {
    public boolean isAdmin() { return "ADMIN".equalsIgnoreCase(role); }
    public boolean isTeacher() { return "TEACHER".equalsIgnoreCase(role); }
    public boolean isStudent() { return "STUDENT".equalsIgnoreCase(role); }
}
""",

    "notification-service/src/main/java/com/edu/notification/security/JwtService.java": """package com.edu.notification.security;
import io.jsonwebtoken.Claims;
import io.jsonwebtoken.Jwts;
import io.jsonwebtoken.security.Keys;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;
import javax.crypto.SecretKey;
import java.nio.charset.StandardCharsets;
@Service
public class JwtService {
    private final SecretKey secretKey;
    private final String expectedIssuer, expectedAudience;
    public JwtService(@Value("${jwt.secret}") String secret, @Value("${jwt.issuer}") String iss, @Value("${jwt.audience}") String aud) {
        this.secretKey = Keys.hmacShaKeyFor(secret.getBytes(StandardCharsets.UTF_8)); this.expectedIssuer = iss; this.expectedAudience = aud;
    }
    public AuthPrincipal validateAndParse(String token) {
        Claims claims = Jwts.parser().verifyWith(secretKey).requireIssuer(expectedIssuer).requireAudience(expectedAudience).build().parseSignedClaims(token).getPayload();
        Number uid = claims.get("userId", Number.class);
        return new AuthPrincipal(uid != null ? uid.longValue() : Long.parseLong(claims.getSubject()), claims.get("role", String.class).toUpperCase());
    }
}
""",

    "notification-service/src/main/java/com/edu/notification/security/JwtAuthFilter.java": """package com.edu.notification.security;
import com.fasterxml.jackson.databind.ObjectMapper;
import jakarta.servlet.FilterChain;
import jakarta.servlet.ServletException;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import org.springframework.http.HttpStatus;
import org.springframework.http.MediaType;
import org.springframework.stereotype.Component;
import org.springframework.web.filter.OncePerRequestFilter;
import java.io.IOException;
import java.util.Map;
@Component
public class JwtAuthFilter extends OncePerRequestFilter {
    private final JwtService jwtService; private final ObjectMapper objectMapper;
    public JwtAuthFilter(JwtService jwtService, ObjectMapper objectMapper) { this.jwtService = jwtService; this.objectMapper = objectMapper; }
    @Override protected boolean shouldNotFilter(HttpServletRequest request) { return request.getRequestURI().startsWith("/api/debug") || request.getRequestURI().startsWith("/actuator"); }
    @Override protected void doFilterInternal(HttpServletRequest req, HttpServletResponse res, FilterChain chain) throws ServletException, IOException {
        String auth = req.getHeader("Authorization");
        if (auth == null || !auth.startsWith("Bearer ")) { res.setStatus(401); objectMapper.writeValue(res.getWriter(), Map.of("code", "UNAUTHORIZED")); return; }
        try { jwtService.validateAndParse(auth.substring(7).trim()); } catch (Exception e) { res.setStatus(401); objectMapper.writeValue(res.getWriter(), Map.of("code", "INVALID_JWT")); return; }
        chain.doFilter(req, res);
    }
}
""",

    "notification-service/src/main/java/com/edu/notification/config/RabbitTopologyConfig.java": """package com.edu.notification.config;

import org.springframework.amqp.core.*;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;

@Configuration
public class RabbitTopologyConfig {
    public static final String SAGA_EXCHANGE = "edu.saga.exchange";
    public static final String CONFIRMED_QUEUE = "enrollment.confirmed.queue";
    public static final String CONFIRMED_ROUTING_KEY = "enrollment.confirmed";
    public static final String DLX_EXCHANGE_NAME = "edu.dlx.exchange";
    public static final String DLQ_ROUTING_KEY = "enrollment.dlq";
    public static final String DLQ_QUEUE_NAME = "enrollment.created.dlq";

    @Bean public DirectExchange sagaExchange() { return ExchangeBuilder.directExchange(SAGA_EXCHANGE).durable(true).build(); }
    @Bean public DirectExchange dlxExchange() { return ExchangeBuilder.directExchange(DLX_EXCHANGE_NAME).durable(true).build(); }
    @Bean public Queue confirmedQueue() { return QueueBuilder.durable(CONFIRMED_QUEUE).withArgument("x-dead-letter-exchange", DLX_EXCHANGE_NAME).withArgument("x-dead-letter-routing-key", DLQ_ROUTING_KEY).build(); }
    @Bean public Queue dlqQueue() { return QueueBuilder.durable(DLQ_QUEUE_NAME).build(); }
    @Bean public Binding confirmedBinding() { return BindingBuilder.bind(confirmedQueue()).to(sagaExchange()).with(CONFIRMED_ROUTING_KEY); }
    @Bean public Binding dlqBinding() { return BindingBuilder.bind(dlqQueue()).to(dlxExchange()).with(DLQ_ROUTING_KEY); }
}
""",

    "notification-service/src/main/java/com/edu/notification/domain/InboxMessageEntity.java": """package com.edu.notification.domain;
import jakarta.persistence.*;
import java.time.Instant;
import java.util.UUID;
@Entity
@Table(name = "inbox_messages", uniqueConstraints = @UniqueConstraint(name = "uk_inbox_event_handler", columnNames = {"event_id", "handler_id"}))
public class InboxMessageEntity {
    @Id @GeneratedValue(strategy = GenerationType.IDENTITY) private Long id;
    @Column(name = "event_id", nullable = false) private UUID eventId;
    @Column(name = "handler_id", nullable = false, length = 100) private String handlerId;
    @Column(nullable = false) private Instant processedAt = Instant.now();
    public InboxMessageEntity() {}
    public InboxMessageEntity(UUID eventId, String handlerId) { this.eventId = eventId; this.handlerId = handlerId; }
    public Long getId() { return id; }
    public UUID getEventId() { return eventId; }
    public String getHandlerId() { return handlerId; }
    public Instant getProcessedAt() { return processedAt; }
}
""",

    "notification-service/src/main/java/com/edu/notification/domain/NotificationEntity.java": """package com.edu.notification.domain;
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
""",

    "notification-service/src/main/java/com/edu/notification/domain/OperationIdempotencyEntity.java": """package com.edu.notification.domain;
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
""",

    "notification-service/src/main/java/com/edu/notification/repository/InboxMessageRepository.java": """package com.edu.notification.repository;
import com.edu.notification.domain.InboxMessageEntity;
import org.springframework.data.jpa.repository.JpaRepository;
import java.util.UUID;
public interface InboxMessageRepository extends JpaRepository<InboxMessageEntity, Long> {
    boolean existsByEventIdAndHandlerId(UUID eventId, String handlerId);
}
""",

    "notification-service/src/main/java/com/edu/notification/repository/NotificationRepository.java": """package com.edu.notification.repository;
import com.edu.notification.domain.NotificationEntity;
import org.springframework.data.jpa.repository.JpaRepository;
public interface NotificationRepository extends JpaRepository<NotificationEntity, Long> {
    long countByActionType(String actionType);
}
""",

    "notification-service/src/main/java/com/edu/notification/repository/OperationIdempotencyRepository.java": """package com.edu.notification.repository;
import com.edu.notification.domain.OperationIdempotencyEntity;
import org.springframework.data.jpa.repository.JpaRepository;
public interface OperationIdempotencyRepository extends JpaRepository<OperationIdempotencyEntity, String> {}
""",

    "notification-service/src/main/java/com/edu/notification/dto/CreateNotificationRequest.java": """package com.edu.notification.dto;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;
public record CreateNotificationRequest(@NotNull Long userId, @NotNull Long courseId, @NotBlank String message) {}
""",

    "notification-service/src/main/java/com/edu/notification/dto/NotificationOfferResponse.java": """package com.edu.notification.dto;
public record NotificationOfferResponse(Long courseId, String messageTemplate) {}
""",

    "notification-service/src/main/java/com/edu/notification/dto/NotificationResponse.java": """package com.edu.notification.dto;

import com.edu.notification.domain.NotificationEntity;
import java.time.Instant;

public record NotificationResponse(Long id, Long enrollmentId, Long userId, Long courseId, String message, String status, String actionType, String sourceEventId, Instant createdAt) {
    public static NotificationResponse fromEntity(NotificationEntity e) {
        return new NotificationResponse(e.getId(), e.getEnrollmentId(), e.getUserId(), e.getCourseId(), e.getMessage(), e.getStatus(), e.getActionType(), e.getSourceEventId(), e.getCreatedAt());
    }
}
""",

    "notification-service/src/main/java/com/edu/notification/service/NotificationHandlerService.java": """package com.edu.notification.service;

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
    public boolean createNotificationIdempotently(UUID eventId, String handlerId, Long enrollmentId, Long userId, Long courseId, String actionType) {
        if (isPostgres) entityManager.createNativeQuery("SELECT pg_advisory_xact_lock(hashtext(:lockKey))").setParameter("lockKey", eventId.toString() + ":" + handlerId).getSingleResult();
        if (inboxRepository.existsByEventIdAndHandlerId(eventId, handlerId)) return false;
        inboxRepository.saveAndFlush(new InboxMessageEntity(eventId, handlerId));
        notificationRepository.saveAndFlush(new NotificationEntity(enrollmentId, userId, courseId, "Вы успешно записаны на курс ID: " + courseId, "SENT", actionType, eventId.toString()));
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
""",

    "notification-service/src/main/java/com/edu/notification/messaging/EnrollmentConfirmedListener.java": """package com.edu.notification.messaging;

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
    private final AtomicInteger deliveryCount = new AtomicInteger(0);
    private final AtomicInteger duplicateSkippedCount = new AtomicInteger(0);

    public EnrollmentConfirmedListener(NotificationHandlerService handlerService, ObjectMapper objectMapper) { this.handlerService = handlerService; this.objectMapper = objectMapper; }

    public void configure(Boolean crashBeforeAckOnce, boolean resetCounters) {
        if (crashBeforeAckOnce != null) this.crashBeforeAckOnce.set(crashBeforeAckOnce);
        if (resetCounters) { deliveryCount.set(0); duplicateSkippedCount.set(0); }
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
            boolean created = handlerService.createNotificationIdempotently(UUID.fromString(eventIdStr), NotificationHandlerService.HANDLER_CONFIRMED, enrollmentId, userId, courseId, "CREATED_BY_EVENT");
            if (!created) duplicateSkippedCount.incrementAndGet();
            if (crashBeforeAckOnce.compareAndSet(true, false)) { channel.basicNack(tag, false, true); return; }
            channel.basicAck(tag, false);
        } catch (Exception ex) { channel.basicReject(tag, false); }
    }
}
""",

    "notification-service/src/main/java/com/edu/notification/controller/NotificationController.java": """package com.edu.notification.controller;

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
        this.handlerService = handlerService; this.listener = listener; this.notificationRepository = notificationRepository; this.inboxRepository = inboxRepository; this.opIdempotencyRepository = opIdempotencyRepository; this.amqpAdmin = amqpAdmin;
    }

    @GetMapping("/notifications/offer")
    public ResponseEntity<?> getNotificationTemplate(@RequestParam(defaultValue = "1") Long courseId, @RequestHeader(defaultValue = "2.0") String apiVersion) {
        return ResponseEntity.ok(new NotificationOfferResponse(courseId, "Вы записаны на курс ID: " + courseId));
    }

    @PostMapping("/notifications/create")
    public ResponseEntity<?> createNotification(@RequestHeader(required = false) String idempotencyKey, @Valid @RequestBody CreateNotificationRequest request) {
        try { return ResponseEntity.ok(handlerService.createOperationIdempotent(idempotencyKey, request)); }
        catch (ResponseStatusException ex) { return ResponseEntity.status(ex.getStatusCode()).body(Map.of("code", ex.getStatusCode().toString(), "message", ex.getReason())); }
    }

    @GetMapping("/notifications")
    public ResponseEntity<List<?>> listNotifications() { return ResponseEntity.ok(handlerService.getAllNotifications()); }

    @PostMapping("/debug/config")
    public Map<String, Object> configure(@RequestParam(required = false) Boolean crashBeforeAckOnce, @RequestParam(defaultValue = "false") boolean resetCounters) {
        listener.configure(crashBeforeAckOnce, resetCounters); return getStats();
    }

    @GetMapping("/debug/stats")
    public Map<String, Object> getStats() {
        Map<String, Object> stats = new LinkedHashMap<>(listener.counters());
        stats.put("inboxCount", inboxRepository.count()); stats.put("createdByEventCount", notificationRepository.countByActionType("CREATED_BY_EVENT")); stats.put("createdByOperationCount", notificationRepository.countByActionType("CREATED_BY_OPERATION")); stats.put("notifications", handlerService.getAllNotifications());
        return stats;
    }

    @PostMapping("/debug/reset-db")
    public Map<String, Object> resetDb() {
        inboxRepository.deleteAll(); notificationRepository.deleteAll(); opIdempotencyRepository.deleteAll();
        try { amqpAdmin.purgeQueue(RabbitTopologyConfig.CONFIRMED_QUEUE, false); amqpAdmin.purgeQueue(RabbitTopologyConfig.DLQ_QUEUE_NAME, false); } catch (Exception ignored) {}
        listener.configure(false, true); return getStats();
    }
}
""",

    # =========================================================================
    # ENROLLMENT (SAGA COORDINATOR)
    # =========================================================================
    "enrollment/Dockerfile": """# syntax=docker/dockerfile:1
FROM maven:3.9-eclipse-temurin-17-alpine AS builder
WORKDIR /app
COPY pom.xml .
COPY src src
RUN --mount=type=cache,target=/root/.m2 mvn clean package -DskipTests
FROM eclipse-temurin:17-jre-alpine
WORKDIR /app
RUN addgroup -S appgroup && adduser -S appuser -G appgroup
USER appuser
COPY --from=builder /app/target/*.jar app.jar
ENTRYPOINT ["java", "-jar", "app.jar"]
""",

    "enrollment/pom.xml": """<?xml version="1.0" encoding="UTF-8"?>
<project xmlns="http://maven.apache.org/POM/4.0.0" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" xsi:schemaLocation="http://maven.apache.org/POM/4.0.0 https://maven.apache.org/xsd/maven-4.0.0.xsd">
    <modelVersion>4.0.0</modelVersion>
    <parent><groupId>org.springframework.boot</groupId><artifactId>spring-boot-starter-parent</artifactId><version>3.2.5</version><relativePath/></parent>
    <groupId>com.edu</groupId><artifactId>enrollment</artifactId><version>0.0.1-SNAPSHOT</version>
    <properties><java.version>17</java.version><resilience4j.version>2.2.0</resilience4j.version></properties>
    <dependencies>
        <dependency><groupId>org.springframework.boot</groupId><artifactId>spring-boot-starter-web</artifactId></dependency>
        <dependency><groupId>org.springframework.boot</groupId><artifactId>spring-boot-starter-webflux</artifactId></dependency>
        <dependency><groupId>org.springframework.boot</groupId><artifactId>spring-boot-starter-data-jpa</artifactId></dependency>
        <dependency><groupId>org.postgresql</groupId><artifactId>postgresql</artifactId><scope>runtime</scope></dependency>
        <dependency><groupId>org.springframework.boot</groupId><artifactId>spring-boot-starter-amqp</artifactId></dependency>
        <dependency><groupId>org.springframework.boot</groupId><artifactId>spring-boot-starter-validation</artifactId></dependency>
        <dependency><groupId>org.springframework.boot</groupId><artifactId>spring-boot-starter-actuator</artifactId></dependency>
        <dependency><groupId>io.github.resilience4j</groupId><artifactId>resilience4j-circuitbreaker</artifactId><version>${resilience4j.version}</version></dependency>
        <dependency><groupId>io.github.resilience4j</groupId><artifactId>resilience4j-bulkhead</artifactId><version>${resilience4j.version}</version></dependency>
        <dependency><groupId>io.github.resilience4j</groupId><artifactId>resilience4j-reactor</artifactId><version>${resilience4j.version}</version></dependency>
        <dependency><groupId>io.jsonwebtoken</groupId><artifactId>jjwt-api</artifactId><version>0.12.5</version></dependency>
        <dependency><groupId>io.jsonwebtoken</groupId><artifactId>jjwt-impl</artifactId><version>0.12.5</version><scope>runtime</scope></dependency>
        <dependency><groupId>io.jsonwebtoken</groupId><artifactId>jjwt-jackson</artifactId><version>0.12.5</version><scope>runtime</scope></dependency>
    </dependencies>
    <build><plugins><plugin><groupId>org.springframework.boot</groupId><artifactId>spring-boot-maven-plugin</artifactId></plugin></plugins></build>
</project>
""",

    "enrollment/src/main/resources/application.yml": """server:
  port: ${SERVER_PORT:8082}
  shutdown: graceful
spring:
  application:
    name: enrollment-service
  lifecycle:
    timeout-per-shutdown-phase: 15s
  datasource:
    url: ${SPRING_DATASOURCE_URL:jdbc:postgresql://localhost:5434/enrollment_db}
    username: ${SPRING_DATASOURCE_USERNAME:postgres}
    password: ${SPRING_DATASOURCE_PASSWORD:postgres}
  jpa:
    hibernate:
      ddl-auto: update
    open-in-view: false
  rabbitmq:
    host: ${SPRING_RABBITMQ_HOST:localhost}
    port: 5672
    username: guest
    password: guest
    publisher-confirm-type: correlated
    publisher-returns: true
    template:
      mandatory: true
services:
  catalog:
    url: ${CATALOG_SERVICE_URL:http://localhost:8081}
  notification:
    url: ${NOTIFICATION_SERVICE_URL:http://localhost:8083}
relay:
  instance-id: relay-1
  enabled: true
  lease-seconds: 5
saga:
  payment-timeout-ms: 2000
  max-compensation-attempts: 3
jwt:
  secret: ${JWT_SECRET:edu-platform-lab5-super-secret-jwt-key-2026-hs256}
  issuer: ${JWT_ISSUER:edu-platform-auth}
  audience: ${JWT_AUDIENCE:edu-platform-api}
management:
  endpoints:
    web:
      exposure:
        include: health,info
""",

    "enrollment/src/main/java/com/edu/enrollment/EnrollmentApplication.java": """package com.edu.enrollment;
import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.scheduling.annotation.EnableScheduling;
@SpringBootApplication
@EnableScheduling
public class EnrollmentApplication { public static void main(String[] args) { SpringApplication.run(EnrollmentApplication.class, args); } }
""",

    "enrollment/src/main/java/com/edu/enrollment/security/AuthPrincipal.java": """package com.edu.enrollment.security;
public record AuthPrincipal(Long userId, String role) {
    public boolean isAdmin() { return "ADMIN".equalsIgnoreCase(role); }
    public boolean isTeacher() { return "TEACHER".equalsIgnoreCase(role); }
    public boolean isStudent() { return "STUDENT".equalsIgnoreCase(role); }
}
""",

    "enrollment/src/main/java/com/edu/enrollment/security/JwtService.java": """package com.edu.enrollment.security;
import io.jsonwebtoken.Claims;
import io.jsonwebtoken.Jwts;
import io.jsonwebtoken.security.Keys;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;
import javax.crypto.SecretKey;
import java.nio.charset.StandardCharsets;
@Service
public class JwtService {
    private final SecretKey secretKey;
    private final String expectedIssuer, expectedAudience;
    public JwtService(@Value("${jwt.secret}") String secret, @Value("${jwt.issuer}") String iss, @Value("${jwt.audience}") String aud) {
        this.secretKey = Keys.hmacShaKeyFor(secret.getBytes(StandardCharsets.UTF_8)); this.expectedIssuer = iss; this.expectedAudience = aud;
    }
    public AuthPrincipal validateAndParse(String token) {
        Claims claims = Jwts.parser().verifyWith(secretKey).requireIssuer(expectedIssuer).requireAudience(expectedAudience).build().parseSignedClaims(token).getPayload();
        Number uid = claims.get("userId", Number.class);
        return new AuthPrincipal(uid != null ? uid.longValue() : Long.parseLong(claims.getSubject()), claims.get("role", String.class).toUpperCase());
    }
}
""",

    "enrollment/src/main/java/com/edu/enrollment/security/JwtAuthFilter.java": """package com.edu.enrollment.security;
import com.fasterxml.jackson.databind.ObjectMapper;
import jakarta.servlet.FilterChain;
import jakarta.servlet.ServletException;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import org.springframework.http.HttpStatus;
import org.springframework.http.MediaType;
import org.springframework.stereotype.Component;
import org.springframework.web.filter.OncePerRequestFilter;
import java.io.IOException;
import java.util.List;
import java.util.Map;
@Component
public class JwtAuthFilter extends OncePerRequestFilter {
    public static final String PRINCIPAL_ATTR = "AUTH_PRINCIPAL";
    private static final List<String> REQUIRED_VERSION_PREFIXES = List.of("/api/enrollment-offers");
    private final JwtService jwtService; private final ObjectMapper objectMapper;
    public JwtAuthFilter(JwtService jwtService, ObjectMapper objectMapper) { this.jwtService = jwtService; this.objectMapper = objectMapper; }
    @Override protected boolean shouldNotFilter(HttpServletRequest request) { return request.getRequestURI().startsWith("/api/debug") || request.getRequestURI().startsWith("/api/resilience") || request.getRequestURI().startsWith("/actuator"); }
    @Override protected void doFilterInternal(HttpServletRequest req, HttpServletResponse res, FilterChain chain) throws ServletException, IOException {
        String auth = req.getHeader("Authorization");
        if (auth == null || !auth.startsWith("Bearer ")) { writeError(res, 401, "UNAUTHORIZED", "Missing token"); return; }
        try {
            AuthPrincipal principal = jwtService.validateAndParse(auth.substring(7).trim());
            req.setAttribute(PRINCIPAL_ATTR, principal);
        } catch (Exception e) { writeError(res, 401, "INVALID_JWT", "JWT validation failed"); return; }
        String path = req.getRequestURI(); String apiVersion = req.getHeader("API-Version");
        boolean versionRequired = REQUIRED_VERSION_PREFIXES.stream().anyMatch(path::startsWith);
        if (versionRequired && (apiVersion == null || (!"1.0".equals(apiVersion) && !"2.0".equals(apiVersion)))) { writeError(res, 400, "INVALID_API_VERSION", "API-Version must be 1.0 or 2.0"); return; }
        else if (apiVersion != null && !apiVersion.isBlank() && !"1.0".equals(apiVersion) && !"2.0".equals(apiVersion)) { writeError(res, 400, "INVALID_API_VERSION", "Unsupported API-Version"); return; }
        chain.doFilter(req, res);
    }
    private void writeError(HttpServletResponse response, int status, String code, String message) throws IOException {
        response.setStatus(status); response.setContentType(MediaType.APPLICATION_JSON_VALUE); objectMapper.writeValue(response.getWriter(), Map.of("code", code, "message", message));
    }
}
""",

    "enrollment/src/main/java/com/edu/enrollment/config/RabbitConfig.java": """package com.edu.enrollment.config;

import jakarta.annotation.PostConstruct;
import org.springframework.amqp.core.*;
import org.springframework.amqp.rabbit.core.RabbitTemplate;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;

@Configuration
public class RabbitConfig {
    public static final String EXCHANGE_NAME = "edu.events.exchange";
    public static final String ROUTING_KEY = "enrollment.created";
    public static final String QUEUE_NAME = "enrollment.created.queue";
    public static final String DLX_EXCHANGE_NAME = "edu.dlx.exchange";
    public static final String DLQ_ROUTING_KEY = "enrollment.dlq";
    public static final String DLQ_QUEUE_NAME = "enrollment.created.dlq";
    public static final String SAGA_EXCHANGE = "edu.saga.exchange";
    public static final String CATALOG_COMMANDS_QUEUE = "catalog.commands.queue";
    public static final String CATALOG_COMMANDS_RK = "catalog.command";
    public static final String PAYMENT_COMMANDS_QUEUE = "payment.commands.queue";
    public static final String PAYMENT_COMMANDS_RK = "payment.command";
    public static final String SAGA_REPLIES_QUEUE = "saga.replies.queue";
    public static final String SAGA_REPLIES_RK = "saga.reply";
    public static final String ENROLLMENT_CONFIRMED_QUEUE = "enrollment.confirmed.queue";
    public static final String ENROLLMENT_CONFIRMED_RK = "enrollment.confirmed";

    private final RabbitTemplate rabbitTemplate;

    public RabbitConfig(RabbitTemplate rabbitTemplate) { this.rabbitTemplate = rabbitTemplate; }

    @PostConstruct
    public void configureReturnsCallback() { rabbitTemplate.setMandatory(true); }

    @Bean public DirectExchange eventsExchange() { return ExchangeBuilder.directExchange(EXCHANGE_NAME).durable(true).build(); }
    @Bean public DirectExchange dlxExchange() { return ExchangeBuilder.directExchange(DLX_EXCHANGE_NAME).durable(true).build(); }
    @Bean public DirectExchange sagaExchange() { return ExchangeBuilder.directExchange(SAGA_EXCHANGE).durable(true).build(); }

    @Bean public Queue enrollmentQueue() { return QueueBuilder.durable(QUEUE_NAME).withArgument("x-dead-letter-exchange", DLX_EXCHANGE_NAME).withArgument("x-dead-letter-routing-key", DLQ_ROUTING_KEY).build(); }
    @Bean public Queue dlqQueue() { return QueueBuilder.durable(DLQ_QUEUE_NAME).build(); }
    @Bean public Queue catalogCommandsQueue() { return QueueBuilder.durable(CATALOG_COMMANDS_QUEUE).build(); }
    @Bean public Queue paymentCommandsQueue() { return QueueBuilder.durable(PAYMENT_COMMANDS_QUEUE).build(); }
    @Bean public Queue sagaRepliesQueue() { return QueueBuilder.durable(SAGA_REPLIES_QUEUE).build(); }
    @Bean public Queue enrollmentConfirmedQueue() { return QueueBuilder.durable(ENROLLMENT_CONFIRMED_QUEUE).withArgument("x-dead-letter-exchange", DLX_EXCHANGE_NAME).withArgument("x-dead-letter-routing-key", DLQ_ROUTING_KEY).build(); }

    @Bean public Binding enrollmentBinding() { return BindingBuilder.bind(enrollmentQueue()).to(eventsExchange()).with(ROUTING_KEY); }
    @Bean public Binding dlqBinding() { return BindingBuilder.bind(dlqQueue()).to(dlxExchange()).with(DLQ_ROUTING_KEY); }
    @Bean public Binding catalogCmdBinding() { return BindingBuilder.bind(catalogCommandsQueue()).to(sagaExchange()).with(CATALOG_COMMANDS_RK); }
    @Bean public Binding paymentCmdBinding() { return BindingBuilder.bind(paymentCommandsQueue()).to(sagaExchange()).with(PAYMENT_COMMANDS_RK); }
    @Bean public Binding sagaRepliesBinding() { return BindingBuilder.bind(sagaRepliesQueue()).to(sagaExchange()).with(SAGA_REPLIES_RK); }
    @Bean public Binding confirmedBinding() { return BindingBuilder.bind(enrollmentConfirmedQueue()).to(sagaExchange()).with(ENROLLMENT_CONFIRMED_RK); }
}
""",

    "enrollment/src/main/java/com/edu/enrollment/config/CatalogClientConfig.java": """package com.edu.enrollment.config;

import com.edu.enrollment.client.CatalogHttpClient;
import com.edu.enrollment.client.NotificationHttpClient;
import io.github.resilience4j.bulkhead.Bulkhead;
import io.github.resilience4j.bulkhead.BulkheadConfig;
import io.github.resilience4j.circuitbreaker.CircuitBreaker;
import io.github.resilience4j.circuitbreaker.CircuitBreakerConfig;
import io.netty.channel.ChannelOption;
import org.springframework.boot.context.properties.EnableConfigurationProperties;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.http.client.reactive.ReactorClientHttpConnector;
import org.springframework.web.reactive.function.client.WebClient;
import org.springframework.web.reactive.function.client.WebClientRequestException;
import org.springframework.web.reactive.function.client.WebClientResponseException;
import org.springframework.web.reactive.function.client.support.WebClientAdapter;
import org.springframework.web.service.invoker.HttpServiceProxyFactory;
import reactor.netty.http.client.HttpClient;
import java.io.IOException;
import java.time.Duration;
import java.util.concurrent.TimeoutException;

@Configuration
@EnableConfigurationProperties({CatalogServiceProperties.class, NotificationServiceProperties.class})
public class CatalogClientConfig {
    @Bean public CatalogHttpClient catalogHttpClient(CatalogServiceProperties props) { return createCatalogHttpClient(props.getUrl()); }
    public CatalogHttpClient createCatalogHttpClient(String baseUrl) {
        HttpClient httpClient = HttpClient.create().option(ChannelOption.CONNECT_TIMEOUT_MILLIS, 250).responseTimeout(Duration.ofMillis(450));
        WebClient webClient = WebClient.builder().baseUrl(baseUrl).clientConnector(new ReactorClientHttpConnector(httpClient)).build();
        return HttpServiceProxyFactory.builderFor(WebClientAdapter.create(webClient)).build().createClient(CatalogHttpClient.class);
    }
    @Bean public NotificationHttpClient notificationHttpClient(NotificationServiceProperties props) { return createNotificationHttpClient(props.getUrl()); }
    public NotificationHttpClient createNotificationHttpClient(String baseUrl) {
        HttpClient httpClient = HttpClient.create().option(ChannelOption.CONNECT_TIMEOUT_MILLIS, 250).responseTimeout(Duration.ofMillis(550));
        WebClient webClient = WebClient.builder().baseUrl(baseUrl).clientConnector(new ReactorClientHttpConnector(httpClient)).build();
        return HttpServiceProxyFactory.builderFor(WebClientAdapter.create(webClient)).build().createClient(NotificationHttpClient.class);
    }
    @Bean public CircuitBreaker catalogCircuitBreaker() { return CircuitBreaker.of("catalog", CircuitBreakerConfig.custom().slidingWindowSize(4).minimumNumberOfCalls(4).failureRateThreshold(50.0f).waitDurationInOpenState(Duration.ofSeconds(10)).permittedNumberOfCallsInHalfOpenState(2).recordException(CatalogClientConfig::isServerOrNetworkFailure).build()); }
    @Bean public Bulkhead catalogBulkhead() { return Bulkhead.of("catalog", BulkheadConfig.custom().maxConcurrentCalls(5).maxWaitDuration(Duration.ZERO).build()); }
    public static boolean isServerOrNetworkFailure(Throwable ex) {
        if (ex == null) return false;
        if (ex instanceof WebClientRequestException || ex instanceof IOException || ex instanceof TimeoutException) return true;
        if (ex instanceof WebClientResponseException resp) return resp.getStatusCode().value() == 503;
        return ex.getCause() != null && ex.getCause() != ex && isServerOrNetworkFailure(ex.getCause());
    }
}
""",

    "enrollment/src/main/java/com/edu/enrollment/config/CatalogServiceProperties.java": """package com.edu.enrollment.config;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Pattern;
import org.springframework.boot.context.properties.ConfigurationProperties;
import org.springframework.validation.annotation.Validated;
@ConfigurationProperties(prefix = "services.catalog")
@Validated
public class CatalogServiceProperties {
    @NotBlank @Pattern(regexp = "^https?://.+") private String url;
    public String getUrl() { return url; }
    public void setUrl(String url) { this.url = url; }
}
""",

    "enrollment/src/main/java/com/edu/enrollment/config/NotificationServiceProperties.java": """package com.edu.enrollment.config;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Pattern;
import org.springframework.boot.context.properties.ConfigurationProperties;
import org.springframework.validation.annotation.Validated;
@ConfigurationProperties(prefix = "services.notification")
@Validated
public class NotificationServiceProperties {
    @NotBlank @Pattern(regexp = "^https?://.+") private String url;
    public String getUrl() { return url; }
    public void setUrl(String url) { this.url = url; }
}
""",

    "enrollment/src/main/java/com/edu/enrollment/client/CatalogHttpClient.java": """package com.edu.enrollment.client;
import com.edu.enrollment.dto.CourseOfferResponse;
import com.edu.enrollment.dto.NotificationOfferResponse;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.RequestHeader;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.service.annotation.GetExchange;
import org.springframework.web.service.annotation.HttpExchange;
import reactor.core.publisher.Mono;
@HttpExchange("/api/courses")
public interface CatalogHttpClient {
    @GetExchange("/{id}/offer")
    Mono<CourseOfferResponse> getCourseOffer(@PathVariable("id") Long id, @RequestParam(defaultValue = "0") long delayMs, @RequestParam(defaultValue = "0") int statusOverride, @RequestHeader("API-Version") String apiVersion, @RequestHeader("Authorization") String authorization);
    @GetExchange("/{id}/notification-template")
    Mono<NotificationOfferResponse> getNotificationTemplate(@PathVariable("id") Long id, @RequestHeader("API-Version") String apiVersion, @RequestHeader("Authorization") String authorization);
}
""",

    "enrollment/src/main/java/com/edu/enrollment/client/NotificationHttpClient.java": """package com.edu.enrollment.client;
import com.edu.enrollment.dto.NotificationOfferResponse;
import org.springframework.web.bind.annotation.RequestHeader;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.service.annotation.GetExchange;
import org.springframework.web.service.annotation.HttpExchange;
import reactor.core.publisher.Mono;
@HttpExchange("/api/notifications")
public interface NotificationHttpClient {
    @GetExchange("/offer")
    Mono<NotificationOfferResponse> getNotificationOffer(@RequestParam("courseId") Long courseId, @RequestHeader("API-Version") String apiVersion, @RequestHeader("Authorization") String authorization);
}
""",

    "enrollment/src/main/java/com/edu/enrollment/domain/EnrollmentEntity.java": """package com.edu.enrollment.domain;
import jakarta.persistence.*;
import java.time.Instant;
@Entity @Table(name = "enrollments")
public class EnrollmentEntity {
    @Id @GeneratedValue(strategy = GenerationType.IDENTITY) private Long id;
    @Column(nullable = false) private Long courseId;
    @Column(nullable = false) private Long userId;
    @Column(nullable = false) private String status = "ACTIVE";
    @Column(nullable = false) private boolean paid = false;
    @Column(nullable = false) private Instant createdAt = Instant.now();
    public EnrollmentEntity() {}
    public EnrollmentEntity(Long courseId, Long userId) { this.courseId = courseId; this.userId = userId; }
    public EnrollmentEntity(Long courseId, Long userId, String status, boolean paid) { this.courseId = courseId; this.userId = userId; this.status = status; this.paid = paid; }
    public Long getId() { return id; }
    public Long getCourseId() { return courseId; }
    public Long getUserId() { return userId; }
    public String getStatus() { return status; }
    public void setStatus(String status) { this.status = status; }
    public boolean isPaid() { return paid; }
    public Instant getCreatedAt() { return createdAt; }
}
""",

    "enrollment/src/main/java/com/edu/enrollment/domain/IdempotencyRecordEntity.java": """package com.edu.enrollment.domain;
import jakarta.persistence.*;
import java.time.Instant;
@Entity @Table(name = "idempotency_records")
public class IdempotencyRecordEntity {
    @Id @Column(name = "idempotency_key", length = 128) private String idempotencyKey;
    @Column(nullable = false) private String requestHash;
    @Column(nullable = false, columnDefinition = "TEXT") private String responseJson;
    @Column(nullable = false) private Instant createdAt = Instant.now();
    public IdempotencyRecordEntity() {}
    public IdempotencyRecordEntity(String idempotencyKey, String requestHash, String responseJson) { this.idempotencyKey = idempotencyKey; this.requestHash = requestHash; this.responseJson = responseJson; }
    public String getIdempotencyKey() { return idempotencyKey; }
    public String getRequestHash() { return requestHash; }
    public String getResponseJson() { return responseJson; }
}
""",

    "enrollment/src/main/java/com/edu/enrollment/domain/OutboxEventEntity.java": """package com.edu.enrollment.domain;
import jakarta.persistence.*;
import java.time.Instant;
import java.util.UUID;
@Entity @Table(name = "outbox_events")
public class OutboxEventEntity {
    public enum Status { PENDING, PUBLISHED, UNROUTABLE }
    @Id private UUID eventId;
    @Column(nullable = false, length = 64) private String commandId;
    @Column(nullable = false) private String eventType;
    @Column(nullable = false) private String exchangeName;
    @Column(nullable = false) private String routingKey;
    @Column(nullable = false, columnDefinition = "TEXT") private String payload;
    @Enumerated(EnumType.STRING) @Column(nullable = false) private Status status = Status.PENDING;
    private String lockedBy;
    private Instant lockedUntil;
    @Column(nullable = false) private int attempts = 0;
    @Column(nullable = false) private Instant createdAt = Instant.now();
    private Instant publishedAt;

    public OutboxEventEntity() {}
    public OutboxEventEntity(UUID eventId, String commandId, String eventType, String exchangeName, String routingKey, String payload) {
        this.eventId = eventId; this.commandId = commandId; this.eventType = eventType; this.exchangeName = exchangeName; this.routingKey = routingKey; this.payload = payload;
    }
    public UUID getEventId() { return eventId; }
    public String getCommandId() { return commandId; }
    public String getEventType() { return eventType; }
    public String getExchangeName() { return exchangeName; }
    public String getRoutingKey() { return routingKey; }
    public String getPayload() { return payload; }
    public Status getStatus() { return status; }
    public void setStatus(Status status) { this.status = status; }
    public String getLockedBy() { return lockedBy; }
    public void setLockedBy(String lockedBy) { this.lockedBy = lockedBy; }
    public Instant getLockedUntil() { return lockedUntil; }
    public void setLockedUntil(Instant lockedUntil) { this.lockedUntil = lockedUntil; }
    public int getAttempts() { return attempts; }
    public void setAttempts(int attempts) { this.attempts = attempts; }
    public Instant getCreatedAt() { return createdAt; }
    public Instant getPublishedAt() { return publishedAt; }
    public void setPublishedAt(Instant publishedAt) { this.publishedAt = publishedAt; }
}
""",

    "enrollment/src/main/java/com/edu/enrollment/domain/SagaInstanceEntity.java": """package com.edu.enrollment.domain;

import jakarta.persistence.*;
import java.math.BigDecimal;
import java.time.Instant;
import java.util.UUID;

@Entity
@Table(name = "saga_instances")
public class SagaInstanceEntity {
    @Id private UUID sagaId;
    @Column(nullable = false) private Long enrollmentId;
    @Column(nullable = false) private Long courseId;
    @Column(nullable = false) private Long userId;
    @Column(nullable = false, precision = 12, scale = 2) private BigDecimal amount;
    @Enumerated(EnumType.STRING) @Column(nullable = false) private SagaState state = SagaState.NEW;
    @Column(length = 128, unique = true) private String idempotencyKey;
    @Column(length = 128) private String requestHash;
    @Column(length = 64) private String reserveCommandId;
    @Column(length = 64) private String debitCommandId;
    @Column(length = 64) private String releaseCommandId;
    @Column(length = 64) private String refundCommandId;
    @Column(length = 64) private String confirmedEventId;
    private String paymentModeOverride;
    private Long paymentDelayMsOverride;
    private Long paymentTimeoutMs;
    private Instant debitDeadlineAt;
    private Instant nextCompensationRetryAt;
    private boolean seatReserved;
    private boolean needReleaseSeat;
    private boolean seatReleased;
    private boolean paymentOutcomeKnown;
    private boolean paymentDebited;
    private boolean needRefund;
    private boolean paymentRefunded;
    private boolean timedOut;
    private int compensationAttempts;
    @Column(nullable = false) private Instant createdAt = Instant.now();
    @Column(nullable = false) private Instant updatedAt = Instant.now();

    public SagaInstanceEntity() {}
    public SagaInstanceEntity(UUID sagaId, Long enrollmentId, Long courseId, Long userId, BigDecimal amount, String idempotencyKey, String requestHash) {
        this.sagaId = sagaId; this.enrollmentId = enrollmentId; this.courseId = courseId; this.userId = userId; this.amount = amount; this.idempotencyKey = idempotencyKey; this.requestHash = requestHash;
    }
    public UUID getSagaId() { return sagaId; }
    public Long getEnrollmentId() { return enrollmentId; }
    public Long getCourseId() { return courseId; }
    public Long getUserId() { return userId; }
    public BigDecimal getAmount() { return amount; }
    public void setAmount(BigDecimal amount) { this.amount = amount; }
    public SagaState getState() { return state; }
    public void setState(SagaState state) { this.state = state; this.updatedAt = Instant.now(); }
    public String getIdempotencyKey() { return idempotencyKey; }
    public String getRequestHash() { return requestHash; }
    public String getReserveCommandId() { return reserveCommandId; }
    public void setReserveCommandId(String reserveCommandId) { this.reserveCommandId = reserveCommandId; }
    public String getDebitCommandId() { return debitCommandId; }
    public void setDebitCommandId(String debitCommandId) { this.debitCommandId = debitCommandId; }
    public String getReleaseCommandId() { return releaseCommandId; }
    public void setReleaseCommandId(String releaseCommandId) { this.releaseCommandId = releaseCommandId; }
    public String getRefundCommandId() { return refundCommandId; }
    public void setRefundCommandId(String refundCommandId) { this.refundCommandId = refundCommandId; }
    public String getConfirmedEventId() { return confirmedEventId; }
    public void setConfirmedEventId(String confirmedEventId) { this.confirmedEventId = confirmedEventId; }
    public String getPaymentModeOverride() { return paymentModeOverride; }
    public void setPaymentModeOverride(String paymentModeOverride) { this.paymentModeOverride = paymentModeOverride; }
    public Long getPaymentDelayMsOverride() { return paymentDelayMsOverride; }
    public void setPaymentDelayMsOverride(Long paymentDelayMsOverride) { this.paymentDelayMsOverride = paymentDelayMsOverride; }
    public Long getPaymentTimeoutMs() { return paymentTimeoutMs; }
    public void setPaymentTimeoutMs(Long paymentTimeoutMs) { this.paymentTimeoutMs = paymentTimeoutMs; }
    public Instant getDebitDeadlineAt() { return debitDeadlineAt; }
    public void setDebitDeadlineAt(Instant debitDeadlineAt) { this.debitDeadlineAt = debitDeadlineAt; }
    public Instant getNextCompensationRetryAt() { return nextCompensationRetryAt; }
    public void setNextCompensationRetryAt(Instant nextCompensationRetryAt) { this.nextCompensationRetryAt = nextCompensationRetryAt; }
    public boolean isSeatReserved() { return seatReserved; }
    public void setSeatReserved(boolean seatReserved) { this.seatReserved = seatReserved; }
    public boolean isNeedReleaseSeat() { return needReleaseSeat; }
    public void setNeedReleaseSeat(boolean needReleaseSeat) { this.needReleaseSeat = needReleaseSeat; }
    public boolean isSeatReleased() { return seatReleased; }
    public void setSeatReleased(boolean seatReleased) { this.seatReleased = seatReleased; }
    public boolean isPaymentOutcomeKnown() { return paymentOutcomeKnown; }
    public void setPaymentOutcomeKnown(boolean paymentOutcomeKnown) { this.paymentOutcomeKnown = paymentOutcomeKnown; }
    public boolean isPaymentDebited() { return paymentDebited; }
    public void setPaymentDebited(boolean paymentDebited) { this.paymentDebited = paymentDebited; }
    public boolean isNeedRefund() { return needRefund; }
    public void setNeedRefund(boolean needRefund) { this.needRefund = needRefund; }
    public boolean isPaymentRefunded() { return paymentRefunded; }
    public void setPaymentRefunded(boolean paymentRefunded) { this.paymentRefunded = paymentRefunded; }
    public boolean isTimedOut() { return timedOut; }
    public void setTimedOut(boolean timedOut) { this.timedOut = timedOut; }
    public int getCompensationAttempts() { return compensationAttempts; }
    public void setCompensationAttempts(int compensationAttempts) { this.compensationAttempts = compensationAttempts; }
    public Instant getCreatedAt() { return createdAt; }
    public Instant getUpdatedAt() { return updatedAt; }
}
""",

    "enrollment/src/main/java/com/edu/enrollment/domain/SagaState.java": """package com.edu.enrollment.domain;
public enum SagaState { NEW, RESERVING, DEBITING, CONFIRMED, COMPENSATING, CANCELLED, MANUAL_REVIEW }
""",

    "enrollment/src/main/java/com/edu/enrollment/domain/SagaTransitionLogEntity.java": """package com.edu.enrollment.domain;
import jakarta.persistence.*;
import java.time.Instant;
import java.util.UUID;
@Entity @Table(name = "saga_transition_logs")
public class SagaTransitionLogEntity {
    @Id @GeneratedValue(strategy = GenerationType.IDENTITY) private Long id;
    @Column(nullable = false) private UUID sagaId;
    private String fromState;
    @Column(nullable = false) private String toState;
    @Column(nullable = false) private String reason;
    private String commandId;
    @Column(nullable = false) private Instant createdAt = Instant.now();
    public SagaTransitionLogEntity() {}
    public SagaTransitionLogEntity(UUID sagaId, String fromState, String toState, String reason, String commandId) {
        this.sagaId = sagaId; this.fromState = fromState; this.toState = toState; this.reason = reason; this.commandId = commandId;
    }
    public Long getId() { return id; }
    public UUID getSagaId() { return sagaId; }
    public String getFromState() { return fromState; }
    public String getToState() { return toState; }
    public String getReason() { return reason; }
    public String getCommandId() { return commandId; }
    public Instant getCreatedAt() { return createdAt; }
}
""",

    "enrollment/src/main/java/com/edu/enrollment/domain/SagaProcessedReplyEntity.java": """package com.edu.enrollment.domain;
import jakarta.persistence.*;
import java.time.Instant;
@Entity @Table(name = "saga_processed_replies")
public class SagaProcessedReplyEntity {
    @Id @Column(length = 160) private String dedupKey;
    @Column(nullable = false) private Instant processedAt = Instant.now();
    public SagaProcessedReplyEntity() {}
    public SagaProcessedReplyEntity(String dedupKey) { this.dedupKey = dedupKey; }
    public String getDedupKey() { return dedupKey; }
    public Instant getProcessedAt() { return processedAt; }
}
""",

    "enrollment/src/main/java/com/edu/enrollment/repository/EnrollmentRepository.java": """package com.edu.enrollment.repository;
import com.edu.enrollment.domain.EnrollmentEntity;
import org.springframework.data.jpa.repository.JpaRepository;
public interface EnrollmentRepository extends JpaRepository<EnrollmentEntity, Long> {}
""",

    "enrollment/src/main/java/com/edu/enrollment/repository/IdempotencyRecordRepository.java": """package com.edu.enrollment.repository;
import com.edu.enrollment.domain.IdempotencyRecordEntity;
import org.springframework.data.jpa.repository.JpaRepository;
public interface IdempotencyRecordRepository extends JpaRepository<IdempotencyRecordEntity, String> {}
""",

    "enrollment/src/main/java/com/edu/enrollment/repository/OutboxEventRepository.java": """package com.edu.enrollment.repository;

import com.edu.enrollment.domain.OutboxEventEntity;
import jakarta.persistence.LockModeType;
import jakarta.persistence.QueryHint;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Lock;
import org.springframework.data.jpa.repository.Modifying;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.jpa.repository.QueryHints;
import org.springframework.data.repository.query.Param;
import java.time.Instant;
import java.util.List;
import java.util.UUID;

public interface OutboxEventRepository extends JpaRepository<OutboxEventEntity, UUID> {
    @Lock(LockModeType.PESSIMISTIC_WRITE)
    @QueryHints({@QueryHint(name = "jakarta.persistence.lock.timeout", value = "-2")})
    @Query("SELECT o FROM OutboxEventEntity o WHERE o.status = 'PENDING' AND (o.lockedUntil IS NULL OR o.lockedUntil < :now) ORDER BY o.createdAt ASC")
    List<OutboxEventEntity> findAvailableForLease(@Param("now") Instant now);

    @Modifying
    @Query("UPDATE OutboxEventEntity o SET o.status = :published, o.publishedAt = :now WHERE o.eventId = :eventId AND o.lockedBy = :ownerId AND o.status = :pending AND (o.lockedUntil IS NULL OR o.lockedUntil >= :now)")
    int markPublishedIfLeaseValid(@Param("eventId") UUID eventId, @Param("ownerId") String ownerId, @Param("now") Instant now, @Param("pending") OutboxEventEntity.Status pending, @Param("published") OutboxEventEntity.Status published);

    List<OutboxEventEntity> findAllByOrderByCreatedAtAsc();
    long countByStatus(OutboxEventEntity.Status status);
}
""",

    "enrollment/src/main/java/com/edu/enrollment/repository/SagaInstanceRepository.java": """package com.edu.enrollment.repository;
import com.edu.enrollment.domain.SagaInstanceEntity;
import com.edu.enrollment.domain.SagaState;
import jakarta.persistence.LockModeType;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Lock;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;
import java.time.Instant;
import java.util.List;
import java.util.Optional;
import java.util.UUID;
public interface SagaInstanceRepository extends JpaRepository<SagaInstanceEntity, UUID> {
    @Lock(LockModeType.PESSIMISTIC_WRITE) @Query("SELECT s FROM SagaInstanceEntity s WHERE s.sagaId = :id") Optional<SagaInstanceEntity> findByIdForUpdate(@Param("id") UUID id);
    Optional<SagaInstanceEntity> findByIdempotencyKey(String idempotencyKey);
    List<SagaInstanceEntity> findByStateAndDebitDeadlineAtBefore(SagaState state, Instant now);
    List<SagaInstanceEntity> findByStateAndNextCompensationRetryAtBefore(SagaState state, Instant now);
    long countByState(SagaState state);
}
""",

    "enrollment/src/main/java/com/edu/enrollment/repository/SagaProcessedReplyRepository.java": """package com.edu.enrollment.repository;
import com.edu.enrollment.domain.SagaProcessedReplyEntity;
import org.springframework.data.jpa.repository.JpaRepository;
public interface SagaProcessedReplyRepository extends JpaRepository<SagaProcessedReplyEntity, String> {}
""",

    "enrollment/src/main/java/com/edu/enrollment/repository/SagaTransitionLogRepository.java": """package com.edu.enrollment.repository;
import com.edu.enrollment.domain.SagaTransitionLogEntity;
import org.springframework.data.jpa.repository.JpaRepository;
import java.util.List;
import java.util.UUID;
public interface SagaTransitionLogRepository extends JpaRepository<SagaTransitionLogEntity, Long> {
    List<SagaTransitionLogEntity> findBySagaIdOrderByIdAsc(UUID sagaId);
}
""",

    "enrollment/src/main/java/com/edu/enrollment/dto/CourseOfferResponse.java": """package com.edu.enrollment.dto;
import java.math.BigDecimal;
public record CourseOfferResponse(Long courseId, String title, BigDecimal price) {}
""",

    "enrollment/src/main/java/com/edu/enrollment/dto/NotificationOfferResponse.java": """package com.edu.enrollment.dto;
public record NotificationOfferResponse(Long courseId, String messageTemplate) {}
""",

    "enrollment/src/main/java/com/edu/enrollment/dto/EnrollmentOfferV2Response.java": """package com.edu.enrollment.dto;
import java.math.BigDecimal;
public record EnrollmentOfferV2Response(Long courseId, String title, BigDecimal price, NotificationOfferResponse notificationOffer, boolean notificationAvailable) {}
""",

    "enrollment/src/main/java/com/edu/enrollment/dto/CreateEnrollmentRequest.java": """package com.edu.enrollment.dto;
import jakarta.validation.constraints.NotNull;
public record CreateEnrollmentRequest(@NotNull Long courseId, @NotNull Long userId, String customRoutingKey, Boolean failBeforeCommit, Boolean simulateLostResponse) {}
""",

    "enrollment/src/main/java/com/edu/enrollment/dto/EnrollmentCreatedEvent.java": """package com.edu.enrollment.dto;
import java.util.UUID;
public record EnrollmentCreatedEvent(UUID eventId, Long enrollmentId, Long courseId, Long userId) {}
""",

    "enrollment/src/main/java/com/edu/enrollment/dto/EnrollmentResponse.java": """package com.edu.enrollment.dto;
import java.time.Instant;
import java.util.UUID;
public record EnrollmentResponse(Long enrollmentId, UUID eventId, Long courseId, Long userId, Instant createdAt) {}
""",

    "enrollment/src/main/java/com/edu/enrollment/dto/ErrorResponse.java": """package com.edu.enrollment.dto;
public record ErrorResponse(String code, String message) {}
""",

    "enrollment/src/main/java/com/edu/enrollment/service/CatalogIntegrationService.java": """package com.edu.enrollment.service;

import com.edu.enrollment.client.CatalogHttpClient;
import com.edu.enrollment.client.NotificationHttpClient;
import com.edu.enrollment.config.CatalogClientConfig;
import com.edu.enrollment.dto.CourseOfferResponse;
import com.edu.enrollment.dto.EnrollmentOfferV2Response;
import com.edu.enrollment.dto.NotificationOfferResponse;
import io.github.resilience4j.bulkhead.Bulkhead;
import io.github.resilience4j.circuitbreaker.CircuitBreaker;
import io.github.resilience4j.reactor.bulkhead.operator.BulkheadOperator;
import io.github.resilience4j.reactor.circuitbreaker.operator.CircuitBreakerOperator;
import org.springframework.stereotype.Service;
import reactor.core.publisher.Mono;
import reactor.util.retry.Retry;
import java.time.Duration;
import java.util.Optional;

@Service
public class CatalogIntegrationService {
    private final CatalogHttpClient catalogHttpClient;
    private final NotificationHttpClient notificationHttpClient;
    private final CircuitBreaker circuitBreaker;
    private final Bulkhead bulkhead;

    public CatalogIntegrationService(CatalogHttpClient catalogHttpClient, NotificationHttpClient notificationHttpClient, CircuitBreaker cb, Bulkhead bh) {
        this.catalogHttpClient = catalogHttpClient; this.notificationHttpClient = notificationHttpClient; this.circuitBreaker = cb; this.bulkhead = bh;
    }

    private Retry buildRetrySpec(String opName, Long courseId) {
        return Retry.backoff(2, Duration.ofMillis(100)).maxBackoff(Duration.ofMillis(250)).jitter(0.0)
                .filter(CatalogClientConfig::isServerOrNetworkFailure);
    }

    public Mono<CourseOfferResponse> fetchCourseOfferV1(Long courseId, long delayMs, int statusOverride, String apiVersion, String authorization) {
        return Mono.defer(() -> catalogHttpClient.getCourseOffer(courseId, delayMs, statusOverride, apiVersion, authorization))
                .retryWhen(buildRetrySpec("catalog_offer", courseId)).timeout(Duration.ofMillis(900))
                .transformDeferred(BulkheadOperator.of(bulkhead)).transformDeferred(CircuitBreakerOperator.of(circuitBreaker));
    }

    public Mono<EnrollmentOfferV2Response> fetchCourseOfferV2(Long courseId, long delayMs, int statusOverride, String apiVersion, String authorization) {
        Mono<CourseOfferResponse> courseMono = Mono.defer(() -> catalogHttpClient.getCourseOffer(courseId, delayMs, statusOverride, apiVersion, authorization))
                .retryWhen(buildRetrySpec("catalog_offer_v2", courseId)).timeout(Duration.ofMillis(850))
                .transformDeferred(BulkheadOperator.of(bulkhead)).transformDeferred(CircuitBreakerOperator.of(circuitBreaker));

        Mono<Optional<NotificationOfferResponse>> notifMono = Mono.defer(() -> notificationHttpClient.getNotificationOffer(courseId, apiVersion, authorization))
                .timeout(Duration.ofMillis(600)).map(Optional::of).onErrorResume(ex -> Mono.just(Optional.empty()));

        return Mono.zip(courseMono, notifMono).timeout(Duration.ofMillis(950)).map(tuple -> {
            CourseOfferResponse c = tuple.getT1();
            Optional<NotificationOfferResponse> notifOpt = tuple.getT2();
            return new EnrollmentOfferV2Response(c.courseId(), c.title(), c.price(), notifOpt.orElse(null), notifOpt.isPresent());
        });
    }

    public Mono<NotificationOfferResponse> fetchNotificationOffer(Long courseId, long delayMs, String apiVersion, String authorization) {
        return Mono.defer(() -> notificationHttpClient.getNotificationOffer(courseId, apiVersion, authorization))
                .retryWhen(buildRetrySpec("notification_offer", courseId)).timeout(Duration.ofMillis(900))
                .transformDeferred(BulkheadOperator.of(bulkhead)).transformDeferred(CircuitBreakerOperator.of(circuitBreaker));
    }
}
""",

    "enrollment/src/main/java/com/edu/enrollment/service/EnrollmentCommandService.java": """package com.edu.enrollment.service;

import com.edu.enrollment.config.RabbitConfig;
import com.edu.enrollment.domain.EnrollmentEntity;
import com.edu.enrollment.domain.IdempotencyRecordEntity;
import com.edu.enrollment.domain.OutboxEventEntity;
import com.edu.enrollment.dto.CreateEnrollmentRequest;
import com.edu.enrollment.dto.EnrollmentCreatedEvent;
import com.edu.enrollment.dto.EnrollmentResponse;
import com.edu.enrollment.repository.EnrollmentRepository;
import com.edu.enrollment.repository.IdempotencyRecordRepository;
import com.edu.enrollment.repository.OutboxEventRepository;
import com.fasterxml.jackson.databind.ObjectMapper;
import jakarta.persistence.EntityManager;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.server.ResponseStatusException;
import javax.sql.DataSource;
import java.sql.Connection;
import java.util.Optional;
import java.util.UUID;

@Service
public class EnrollmentCommandService {
    private final EnrollmentRepository enrollmentRepository;
    private final IdempotencyRecordRepository idempotencyRepository;
    private final OutboxEventRepository outboxRepository;
    private final EntityManager entityManager;
    private final ObjectMapper objectMapper;
    private final boolean isPostgres;

    public EnrollmentCommandService(EnrollmentRepository enrollmentRepository, IdempotencyRecordRepository idempotencyRepository, OutboxEventRepository outboxRepository, EntityManager entityManager, ObjectMapper objectMapper, DataSource dataSource) {
        this.enrollmentRepository = enrollmentRepository; this.idempotencyRepository = idempotencyRepository; this.outboxRepository = outboxRepository; this.entityManager = entityManager; this.objectMapper = objectMapper;
        boolean pg = false;
        try (Connection conn = dataSource.getConnection()) { pg = conn.getMetaData().getDatabaseProductName().toLowerCase().contains("postgres"); } catch (Exception ignored) {}
        this.isPostgres = pg;
    }

    @Transactional
    public EnrollmentResponse createEnrollment(String idempotencyKey, CreateEnrollmentRequest request) {
        if (idempotencyKey == null || idempotencyKey.isBlank()) throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "Idempotency-Key is required");
        if (isPostgres) entityManager.createNativeQuery("SELECT pg_advisory_xact_lock(hashtext(:key))").setParameter("key", idempotencyKey).getSingleResult();
        String requestHash = "courseId=" + request.courseId() + ";userId=" + request.userId();
        Optional<IdempotencyRecordEntity> existing = idempotencyRepository.findById(idempotencyKey);
        if (existing.isPresent()) {
            IdempotencyRecordEntity record = existing.get();
            if (!record.getRequestHash().equals(requestHash)) throw new ResponseStatusException(HttpStatus.CONFLICT, "Idempotency-Key reused");
            try { return objectMapper.readValue(record.getResponseJson(), EnrollmentResponse.class); } catch (Exception e) { throw new RuntimeException(e); }
        }
        try {
            EnrollmentEntity enrollment = enrollmentRepository.saveAndFlush(new EnrollmentEntity(request.courseId(), request.userId()));
            UUID eventId = UUID.randomUUID();
            EnrollmentCreatedEvent payload = new EnrollmentCreatedEvent(eventId, enrollment.getId(), enrollment.getCourseId(), enrollment.getUserId());
            String routingKey = (request.customRoutingKey() != null && !request.customRoutingKey().isBlank()) ? request.customRoutingKey() : RabbitConfig.ROUTING_KEY;
            outboxRepository.saveAndFlush(new OutboxEventEntity(eventId, eventId.toString(), "EnrollmentCreated", RabbitConfig.EXCHANGE_NAME, routingKey, objectMapper.writeValueAsString(payload)));
            EnrollmentResponse response = new EnrollmentResponse(enrollment.getId(), eventId, enrollment.getCourseId(), enrollment.getUserId(), enrollment.getCreatedAt());
            idempotencyRepository.saveAndFlush(new IdempotencyRecordEntity(idempotencyKey, requestHash, objectMapper.writeValueAsString(response)));
            if (Boolean.TRUE.equals(request.failBeforeCommit())) throw new IllegalStateException("Simulated failure");
            return response;
        } catch (ResponseStatusException | IllegalStateException e) { throw e; }
        catch (Exception e) { throw new RuntimeException(e); }
    }
}
""",

    "enrollment/src/main/java/com/edu/enrollment/service/OutboxRelayService.java": """package com.edu.enrollment.service;

import com.edu.enrollment.domain.OutboxEventEntity;
import com.edu.enrollment.repository.OutboxEventRepository;
import org.springframework.amqp.core.Message;
import org.springframework.amqp.core.MessageBuilder;
import org.springframework.amqp.core.MessageDeliveryMode;
import org.springframework.amqp.core.MessageProperties;
import org.springframework.amqp.rabbit.connection.CorrelationData;
import org.springframework.amqp.rabbit.core.RabbitTemplate;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Service;
import org.springframework.transaction.support.TransactionTemplate;
import java.nio.charset.StandardCharsets;
import java.time.Instant;
import java.util.*;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.atomic.AtomicBoolean;

@Service
public class OutboxRelayService {
    private final OutboxEventRepository outboxRepository;
    private final RabbitTemplate rabbitTemplate;
    private final TransactionTemplate transactionTemplate;
    private final String instanceId;
    private final long leaseSeconds;
    private final AtomicBoolean relayEnabled;

    public OutboxRelayService(OutboxEventRepository outboxRepository, RabbitTemplate rabbitTemplate, TransactionTemplate transactionTemplate, @Value("${relay.instance-id:relay-1}") String instanceId, @Value("${relay.lease-seconds:5}") long leaseSeconds, @Value("${relay.enabled:true}") boolean enabled) {
        this.outboxRepository = outboxRepository; this.rabbitTemplate = rabbitTemplate; this.transactionTemplate = transactionTemplate; this.instanceId = instanceId; this.leaseSeconds = leaseSeconds; this.relayEnabled = new AtomicBoolean(enabled);
    }

    public void setRelayEnabled(boolean enabled) { this.relayEnabled.set(enabled); }
    public boolean isRelayEnabled() { return this.relayEnabled.get(); }

    public List<OutboxEventEntity> acquireBatch(String ownerId, long durationSeconds) {
        return transactionTemplate.execute(status -> {
            Instant now = Instant.now();
            List<OutboxEventEntity> available = outboxRepository.findAvailableForLease(now);
            List<OutboxEventEntity> claimed = new ArrayList<>();
            for (OutboxEventEntity ev : available) {
                ev.setLockedBy(ownerId); ev.setLockedUntil(now.plusSeconds(durationSeconds)); ev.setAttempts(ev.getAttempts() + 1);
                claimed.add(outboxRepository.save(ev));
            }
            return claimed;
        });
    }

    @Scheduled(fixedDelay = 200)
    public void scheduledPoll() {
        if (!relayEnabled.get()) return;
        processPendingOutbox(instanceId, leaseSeconds);
    }

    public int processPendingOutbox(String ownerId, long durationSeconds) {
        List<OutboxEventEntity> claimed = acquireBatch(ownerId, durationSeconds);
        int publishedCount = 0;
        if (claimed != null) { for (OutboxEventEntity event : claimed) { if (publishSingleClaimedEvent(event.getEventId(), ownerId)) publishedCount++; } }
        return publishedCount;
    }

    public boolean publishSingleClaimedEvent(UUID eventId, String ownerId) {
        Optional<OutboxEventEntity> opt = outboxRepository.findById(eventId);
        if (opt.isEmpty()) return false;
        OutboxEventEntity event = opt.get();
        if (!ownerId.equals(event.getLockedBy()) || event.getStatus() != OutboxEventEntity.Status.PENDING) return false;
        try {
            CorrelationData correlationData = new CorrelationData(eventId.toString());
            Message message = MessageBuilder.withBody(event.getPayload().getBytes(StandardCharsets.UTF_8))
                    .setContentType(MessageProperties.CONTENT_TYPE_JSON).setDeliveryMode(MessageDeliveryMode.PERSISTENT)
                    .setMessageId(event.getCommandId()).setHeader("eventType", event.getEventType()).setHeader("commandId", event.getCommandId()).build();
            rabbitTemplate.send(event.getExchangeName(), event.getRoutingKey(), message, correlationData);
            CorrelationData.Confirm confirm = correlationData.getFuture().get(5, TimeUnit.SECONDS);
            boolean acked = confirm != null && confirm.isAck();
            boolean returnedUnroutable = correlationData.getReturned() != null;
            if (!acked || returnedUnroutable) {
                if (returnedUnroutable) transactionTemplate.executeWithoutResult(st -> outboxRepository.findById(eventId).ifPresent(e -> { e.setStatus(OutboxEventEntity.Status.UNROUTABLE); outboxRepository.save(e); }));
                return false;
            }
            return Boolean.TRUE.equals(transactionTemplate.execute(st -> {
                int updated = outboxRepository.markPublishedIfLeaseValid(eventId, ownerId, Instant.now(), OutboxEventEntity.Status.PENDING, OutboxEventEntity.Status.PUBLISHED);
                return updated > 0;
            }));
        } catch (Exception e) { return false; }
    }
}
""",

    "enrollment/src/main/java/com/edu/enrollment/service/PaidEnrollmentSagaService.java": """package com.edu.enrollment.service;

import com.edu.enrollment.config.RabbitConfig;
import com.edu.enrollment.domain.*;
import com.edu.enrollment.repository.*;
import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import jakarta.persistence.EntityManager;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.HttpStatus;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.server.ResponseStatusException;
import javax.sql.DataSource;
import java.math.BigDecimal;
import java.sql.Connection;
import java.time.Instant;
import java.util.*;
import java.util.concurrent.atomic.AtomicInteger;
import java.util.concurrent.atomic.AtomicLong;

@Service
public class PaidEnrollmentSagaService {
    private final EnrollmentRepository enrollmentRepository;
    private final SagaInstanceRepository sagaRepository;
    private final SagaTransitionLogRepository logRepository;
    private final SagaProcessedReplyRepository processedReplyRepository;
    private final OutboxEventRepository outboxRepository;
    private final EntityManager entityManager;
    private final ObjectMapper objectMapper;
    private final boolean isPostgres;
    private final AtomicLong defaultPaymentTimeoutMs;
    private final AtomicInteger maxCompensationAttempts;

    public PaidEnrollmentSagaService(EnrollmentRepository enrollmentRepository, SagaInstanceRepository sagaRepository, SagaTransitionLogRepository logRepository, SagaProcessedReplyRepository processedReplyRepository, OutboxEventRepository outboxRepository, EntityManager entityManager, ObjectMapper objectMapper, DataSource dataSource, @Value("${saga.payment-timeout-ms:2000}") long paymentTimeoutMs, @Value("${saga.max-compensation-attempts:3}") int maxCompAttempts) {
        this.enrollmentRepository = enrollmentRepository; this.sagaRepository = sagaRepository; this.logRepository = logRepository; this.processedReplyRepository = processedReplyRepository; this.outboxRepository = outboxRepository; this.entityManager = entityManager; this.objectMapper = objectMapper;
        this.defaultPaymentTimeoutMs = new AtomicLong(paymentTimeoutMs); this.maxCompensationAttempts = new AtomicInteger(maxCompAttempts);
        boolean pg = false;
        try (Connection conn = dataSource.getConnection()) { pg = conn.getMetaData().getDatabaseProductName().toLowerCase().contains("postgres"); } catch (Exception ignored) {}
        this.isPostgres = pg;
    }

    public record StartPaidEnrollmentRequest(Long courseId, Long userId, BigDecimal amount, String paymentMode, Long paymentDelayMs, Long paymentTimeoutMs) {}

    public void configure(Long paymentTimeoutMs, Integer maxCompensationAttempts) {
        if (paymentTimeoutMs != null) this.defaultPaymentTimeoutMs.set(paymentTimeoutMs);
        if (maxCompensationAttempts != null) this.maxCompensationAttempts.set(maxCompensationAttempts);
    }

    public Map<String, Object> configState() { return Map.of("defaultPaymentTimeoutMs", defaultPaymentTimeoutMs.get(), "maxCompensationAttempts", maxCompensationAttempts.get()); }

    @Transactional
    public Map<String, Object> startPaidEnrollment(String idempotencyKey, StartPaidEnrollmentRequest req) {
        String requestHash = "courseId=" + req.courseId() + ";userId=" + req.userId();
        if (idempotencyKey != null && !idempotencyKey.isBlank()) {
            if (isPostgres) entityManager.createNativeQuery("SELECT pg_advisory_xact_lock(hashtext(:key))").setParameter("key", "paid:" + idempotencyKey).getSingleResult();
            Optional<SagaInstanceEntity> existing = sagaRepository.findByIdempotencyKey(idempotencyKey);
            if (existing.isPresent()) {
                SagaInstanceEntity s = existing.get();
                if (s.getRequestHash() != null && !s.getRequestHash().equals(requestHash)) throw new ResponseStatusException(HttpStatus.CONFLICT, "Idempotency-Key reused");
                return toSagaSummary(s);
            }
        }
        BigDecimal amount = req.amount() != null ? req.amount() : new BigDecimal("12000.00");
        EnrollmentEntity enrollment = enrollmentRepository.saveAndFlush(new EnrollmentEntity(req.courseId(), req.userId(), "PENDING", true));
        UUID sagaId = UUID.randomUUID();
        SagaInstanceEntity saga = new SagaInstanceEntity(sagaId, enrollment.getId(), req.courseId(), req.userId(), amount, (idempotencyKey != null && !idempotencyKey.isBlank()) ? idempotencyKey : null, requestHash);
        saga.setPaymentModeOverride(req.paymentMode()); saga.setPaymentDelayMsOverride(req.paymentDelayMs()); saga.setPaymentTimeoutMs(req.paymentTimeoutMs() != null ? req.paymentTimeoutMs() : defaultPaymentTimeoutMs.get());
        sagaRepository.save(saga);
        logTransition(sagaId, null, SagaState.NEW.name(), "Paid enrollment Saga created", null);

        String reserveCmdId = UUID.randomUUID().toString();
        saga.setState(SagaState.RESERVING); saga.setReserveCommandId(reserveCmdId); sagaRepository.save(saga);
        logTransition(sagaId, SagaState.NEW.name(), SagaState.RESERVING.name(), "Enqueued ReserveSeatCommand", reserveCmdId);
        enqueueSagaOutbox(reserveCmdId, "ReserveSeatCommand", RabbitConfig.CATALOG_COMMANDS_RK, Map.of("commandType", "ReserveSeatCommand", "commandId", reserveCmdId, "sagaId", sagaId.toString(), "enrollmentId", enrollment.getId(), "courseId", req.courseId(), "userId", req.userId()));
        return toSagaSummary(saga);
    }

    @Transactional
    public void handleReply(JsonNode node) {
        String replyType = node.path("replyType").asText("");
        String commandId = node.path("commandId").asText("");
        String sagaIdStr = node.path("sagaId").asText("");
        int attempt = node.path("attempt").asInt(1);
        if (sagaIdStr.isBlank() || commandId.isBlank()) return;
        UUID sagaId = UUID.fromString(sagaIdStr);
        String dedupKey = "PaymentRefundFailedReply".equals(replyType) ? sagaId + ":" + commandId + ":" + replyType + ":" + attempt : sagaId + ":" + commandId + ":" + replyType;
        if (processedReplyRepository.existsById(dedupKey)) return;
        processedReplyRepository.saveAndFlush(new SagaProcessedReplyEntity(dedupKey));

        SagaInstanceEntity saga = sagaRepository.findByIdForUpdate(sagaId).orElse(null);
        if (saga == null) return;

        switch (replyType) {
            case "SeatReservedReply" -> onSeatReserved(saga, node, commandId);
            case "SeatReservationFailedReply" -> onSeatReservationFailed(saga, commandId);
            case "PaymentSucceededReply" -> onPaymentSucceeded(saga, commandId);
            case "PaymentDeclinedReply" -> onPaymentDeclined(saga, commandId);
            case "SeatReleasedReply" -> onSeatReleased(saga, commandId);
            case "PaymentRefundedReply" -> onPaymentRefunded(saga, commandId);
            case "PaymentRefundFailedReply" -> onPaymentRefundFailed(saga, commandId);
        }
    }

    private void onSeatReserved(SagaInstanceEntity saga, JsonNode node, String commandId) {
        if (saga.getState() != SagaState.RESERVING) return;
        saga.setSeatReserved(true);
        if (node.has("price") && !node.get("price").isNull()) saga.setAmount(new BigDecimal(node.path("price").asText(saga.getAmount().toPlainString())));
        String debitCmdId = UUID.randomUUID().toString();
        long timeoutMs = saga.getPaymentTimeoutMs() != null ? saga.getPaymentTimeoutMs() : defaultPaymentTimeoutMs.get();
        saga.setState(SagaState.DEBITING); saga.setDebitCommandId(debitCmdId); saga.setDebitDeadlineAt(Instant.now().plusMillis(timeoutMs)); sagaRepository.save(saga);
        logTransition(saga.getSagaId(), SagaState.RESERVING.name(), SagaState.DEBITING.name(), "Seat reserved; enqueued DebitPaymentCommand", debitCmdId);

        Map<String, Object> cmd = new LinkedHashMap<>();
        cmd.put("commandType", "DebitPaymentCommand"); cmd.put("commandId", debitCmdId); cmd.put("sagaId", saga.getSagaId().toString());
        cmd.put("enrollmentId", saga.getEnrollmentId()); cmd.put("userId", saga.getUserId()); cmd.put("amount", saga.getAmount());
        if (saga.getPaymentModeOverride() != null) cmd.put("paymentMode", saga.getPaymentModeOverride());
        if (saga.getPaymentDelayMsOverride() != null) cmd.put("paymentDelayMs", saga.getPaymentDelayMsOverride());
        enqueueSagaOutbox(debitCmdId, "DebitPaymentCommand", RabbitConfig.PAYMENT_COMMANDS_RK, cmd);
    }

    private void onSeatReservationFailed(SagaInstanceEntity saga, String commandId) {
        if (saga.getState() != SagaState.RESERVING) return;
        saga.setState(SagaState.CANCELLED); sagaRepository.save(saga); updateEnrollmentStatus(saga.getEnrollmentId(), "CANCELLED");
        logTransition(saga.getSagaId(), SagaState.RESERVING.name(), SagaState.CANCELLED.name(), "Seat reservation failed", commandId);
    }

    private void onPaymentSucceeded(SagaInstanceEntity saga, String commandId) {
        if (saga.getState() == SagaState.DEBITING) {
            saga.setPaymentOutcomeKnown(true); saga.setPaymentDebited(true); saga.setState(SagaState.CONFIRMED);
            String confirmedEventId = UUID.randomUUID().toString(); saga.setConfirmedEventId(confirmedEventId); sagaRepository.save(saga); updateEnrollmentStatus(saga.getEnrollmentId(), "CONFIRMED");
            logTransition(saga.getSagaId(), SagaState.DEBITING.name(), SagaState.CONFIRMED.name(), "Payment succeeded; enqueued EnrollmentConfirmed", confirmedEventId);
            enqueueSagaOutbox(confirmedEventId, "EnrollmentConfirmed", RabbitConfig.ENROLLMENT_CONFIRMED_RK, Map.of("eventId", confirmedEventId, "eventType", "EnrollmentConfirmed", "sagaId", saga.getSagaId().toString(), "enrollmentId", saga.getEnrollmentId(), "courseId", saga.getCourseId(), "userId", saga.getUserId(), "occurredAt", Instant.now().toString()));
            return;
        }
        if (saga.getState() == SagaState.COMPENSATING) {
            saga.setPaymentOutcomeKnown(true); saga.setPaymentDebited(true); saga.setNeedRefund(true);
            if (saga.getRefundCommandId() == null) saga.setRefundCommandId(UUID.randomUUID().toString());
            sagaRepository.save(saga);
            logTransition(saga.getSagaId(), SagaState.COMPENSATING.name(), SagaState.COMPENSATING.name(), "Late PaymentSucceeded; enqueued RefundPaymentCommand", saga.getRefundCommandId());
            enqueueRefundCommand(saga, 1);
        }
    }

    private void onPaymentDeclined(SagaInstanceEntity saga, String commandId) {
        if (saga.getState() == SagaState.DEBITING) {
            saga.setPaymentOutcomeKnown(true); saga.setPaymentDebited(false); saga.setNeedReleaseSeat(saga.isSeatReserved()); saga.setNeedRefund(false); saga.setState(SagaState.COMPENSATING);
            String releaseCmdId = UUID.randomUUID().toString(); saga.setReleaseCommandId(releaseCmdId); sagaRepository.save(saga);
            logTransition(saga.getSagaId(), SagaState.DEBITING.name(), SagaState.COMPENSATING.name(), "Payment declined; enqueued ReleaseSeatCommand", releaseCmdId);
            enqueueReleaseSeatCommand(saga);
            return;
        }
        if (saga.getState() == SagaState.COMPENSATING) {
            saga.setPaymentOutcomeKnown(true); saga.setPaymentDebited(false); saga.setNeedRefund(false); sagaRepository.save(saga);
            logTransition(saga.getSagaId(), SagaState.COMPENSATING.name(), SagaState.COMPENSATING.name(), "Late PaymentDeclined", commandId);
            tryCompleteCancellation(saga, commandId);
        }
    }

    private void onSeatReleased(SagaInstanceEntity saga, String commandId) {
        if (saga.getState() != SagaState.COMPENSATING) return;
        saga.setSeatReleased(true); sagaRepository.save(saga);
        logTransition(saga.getSagaId(), SagaState.COMPENSATING.name(), SagaState.COMPENSATING.name(), "Seat release confirmed", commandId);
        tryCompleteCancellation(saga, commandId);
    }

    private void onPaymentRefunded(SagaInstanceEntity saga, String commandId) {
        if (saga.getState() != SagaState.COMPENSATING) return;
        saga.setPaymentRefunded(true); saga.setNextCompensationRetryAt(null); sagaRepository.save(saga);
        logTransition(saga.getSagaId(), SagaState.COMPENSATING.name(), SagaState.COMPENSATING.name(), "Payment refund confirmed", commandId);
        tryCompleteCancellation(saga, commandId);
    }

    private void onPaymentRefundFailed(SagaInstanceEntity saga, String commandId) {
        if (saga.getState() != SagaState.COMPENSATING) return;
        int attempts = saga.getCompensationAttempts() + 1; saga.setCompensationAttempts(attempts);
        int limit = maxCompensationAttempts.get();
        if (attempts >= limit) {
            saga.setState(SagaState.MANUAL_REVIEW); saga.setNextCompensationRetryAt(null); sagaRepository.save(saga); updateEnrollmentStatus(saga.getEnrollmentId(), "MANUAL_REVIEW");
            logTransition(saga.getSagaId(), SagaState.COMPENSATING.name(), SagaState.MANUAL_REVIEW.name(), "Refund failed; escalated", commandId);
        } else {
            saga.setNextCompensationRetryAt(Instant.now().plusMillis(700)); sagaRepository.save(saga);
            logTransition(saga.getSagaId(), SagaState.COMPENSATING.name(), SagaState.COMPENSATING.name(), "Refund failed; scheduled retry", commandId);
        }
    }

    private void tryCompleteCancellation(SagaInstanceEntity saga, String commandId) {
        boolean seatDone = !saga.isNeedReleaseSeat() || saga.isSeatReleased();
        boolean paymentDone = saga.isPaymentOutcomeKnown() && (!saga.isNeedRefund() || saga.isPaymentRefunded());
        if (seatDone && paymentDone) {
            saga.setState(SagaState.CANCELLED); sagaRepository.save(saga); updateEnrollmentStatus(saga.getEnrollmentId(), "CANCELLED");
            logTransition(saga.getSagaId(), SagaState.COMPENSATING.name(), SagaState.CANCELLED.name(), "All compensations confirmed", commandId);
        }
    }

    @Scheduled(fixedDelay = 250)
    @Transactional
    public void processTimeoutsAndCompensationRetries() {
        Instant now = Instant.now();
        for (SagaInstanceEntity candidate : sagaRepository.findByStateAndDebitDeadlineAtBefore(SagaState.DEBITING, now)) {
            SagaInstanceEntity saga = sagaRepository.findByIdForUpdate(candidate.getSagaId()).orElse(null);
            if (saga == null || saga.getState() != SagaState.DEBITING) continue;
            saga.setTimedOut(true); saga.setNeedReleaseSeat(saga.isSeatReserved()); saga.setState(SagaState.COMPENSATING);
            String releaseCmdId = UUID.randomUUID().toString(); saga.setReleaseCommandId(releaseCmdId); sagaRepository.save(saga);
            logTransition(saga.getSagaId(), SagaState.DEBITING.name(), SagaState.COMPENSATING.name(), "Timeout exceeded; enqueued ReleaseSeatCommand", releaseCmdId);
            enqueueReleaseSeatCommand(saga);
        }
        for (SagaInstanceEntity candidate : sagaRepository.findByStateAndNextCompensationRetryAtBefore(SagaState.COMPENSATING, now)) {
            SagaInstanceEntity saga = sagaRepository.findByIdForUpdate(candidate.getSagaId()).orElse(null);
            if (saga == null || saga.getState() != SagaState.COMPENSATING || saga.getNextCompensationRetryAt() == null) continue;
            saga.setNextCompensationRetryAt(null); sagaRepository.save(saga);
            enqueueRefundCommand(saga, saga.getCompensationAttempts() + 1);
        }
    }

    @Transactional
    public Map<String, Object> replayCommand(UUID sagaId, String type) {
        SagaInstanceEntity saga = sagaRepository.findById(sagaId).orElseThrow();
        if ("RESERVE".equalsIgnoreCase(type) && saga.getReserveCommandId() != null) {
            enqueueSagaOutbox(saga.getReserveCommandId(), "ReserveSeatCommand", RabbitConfig.CATALOG_COMMANDS_RK, Map.of("commandType", "ReserveSeatCommand", "commandId", saga.getReserveCommandId(), "sagaId", saga.getSagaId().toString(), "enrollmentId", saga.getEnrollmentId(), "courseId", saga.getCourseId(), "userId", saga.getUserId()));
            return Map.of("replayed", "ReserveSeatCommand");
        }
        if ("DEBIT".equalsIgnoreCase(type) && saga.getDebitCommandId() != null) {
            enqueueSagaOutbox(saga.getDebitCommandId(), "DebitPaymentCommand", RabbitConfig.PAYMENT_COMMANDS_RK, Map.of("commandType", "DebitPaymentCommand", "commandId", saga.getDebitCommandId(), "sagaId", saga.getSagaId().toString(), "enrollmentId", saga.getEnrollmentId(), "userId", saga.getUserId(), "amount", saga.getAmount()));
            return Map.of("replayed", "DebitPaymentCommand");
        }
        return Map.of("error", "Command not available");
    }

    @Transactional
    public Map<String, Object> replayReply(UUID sagaId, String replyType) {
        SagaInstanceEntity saga = sagaRepository.findById(sagaId).orElseThrow();
        String cmdId = "SeatReservedReply".equals(replyType) ? saga.getReserveCommandId() : saga.getDebitCommandId();
        enqueueSagaOutbox(cmdId, replyType, RabbitConfig.SAGA_REPLIES_RK, Map.of("replyType", replyType, "commandId", cmdId, "sagaId", saga.getSagaId().toString(), "success", true, "attempt", 1, "detail", "Simulated duplicate"));
        return Map.of("replayedReply", replyType);
    }

    private void enqueueReleaseSeatCommand(SagaInstanceEntity saga) {
        enqueueSagaOutbox(saga.getReleaseCommandId(), "ReleaseSeatCommand", RabbitConfig.CATALOG_COMMANDS_RK, Map.of("commandType", "ReleaseSeatCommand", "commandId", saga.getReleaseCommandId(), "originalReserveCommandId", saga.getReserveCommandId(), "sagaId", saga.getSagaId().toString(), "enrollmentId", saga.getEnrollmentId(), "courseId", saga.getCourseId(), "userId", saga.getUserId()));
    }

    private void enqueueRefundCommand(SagaInstanceEntity saga, int attempt) {
        enqueueSagaOutbox(saga.getRefundCommandId(), "RefundPaymentCommand", RabbitConfig.PAYMENT_COMMANDS_RK, Map.of("commandType", "RefundPaymentCommand", "commandId", saga.getRefundCommandId(), "originalDebitCommandId", saga.getDebitCommandId(), "sagaId", saga.getSagaId().toString(), "attempt", attempt));
    }

    private void enqueueSagaOutbox(String commandId, String eventType, String routingKey, Map<String, Object> payload) {
        try { outboxRepository.save(new OutboxEventEntity(UUID.randomUUID(), commandId, eventType, RabbitConfig.SAGA_EXCHANGE, routingKey, objectMapper.writeValueAsString(payload))); }
        catch (Exception e) { throw new RuntimeException(e); }
    }

    private void updateEnrollmentStatus(Long enrollmentId, String status) {
        enrollmentRepository.findById(enrollmentId).ifPresent(e -> { e.setStatus(status); enrollmentRepository.save(e); });
    }

    private void logTransition(UUID sagaId, String fromState, String toState, String reason, String commandId) {
        logRepository.save(new SagaTransitionLogEntity(sagaId, fromState, toState, reason, commandId));
    }

    public SagaInstanceEntity findEntity(UUID sagaId) { return sagaRepository.findById(sagaId).orElse(null); }

    public Map<String, Object> getSagaDetails(UUID sagaId) {
        SagaInstanceEntity saga = sagaRepository.findById(sagaId).orElse(null);
        if (saga == null) return null;
        Map<String, Object> res = toSagaSummary(saga);
        res.put("enrollmentStatus", enrollmentRepository.findById(saga.getEnrollmentId()).map(EnrollmentEntity::getStatus).orElse("UNKNOWN"));
        res.put("transitions", logRepository.findBySagaIdOrderByIdAsc(sagaId));
        return res;
    }

    public Map<String, Object> toSagaSummary(SagaInstanceEntity s) {
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("sagaId", s.getSagaId().toString()); m.put("enrollmentId", s.getEnrollmentId()); m.put("courseId", s.getCourseId()); m.put("userId", s.getUserId()); m.put("amount", s.getAmount()); m.put("state", s.getState().name());
        m.put("seatReserved", s.isSeatReserved()); m.put("seatReleased", s.isSeatReleased()); m.put("paymentOutcomeKnown", s.isPaymentOutcomeKnown()); m.put("paymentDebited", s.isPaymentDebited()); m.put("paymentRefunded", s.isPaymentRefunded());
        m.put("timedOut", s.isTimedOut()); m.put("compensationAttempts", s.getCompensationAttempts());
        m.put("reserveCommandId", s.getReserveCommandId()); m.put("debitCommandId", s.getDebitCommandId()); m.put("releaseCommandId", s.getReleaseCommandId()); m.put("refundCommandId", s.getRefundCommandId()); m.put("confirmedEventId", s.getConfirmedEventId());
        return m;
    }
}
""",

    "enrollment/src/main/java/com/edu/enrollment/service/SagaReplyListener.java": """package com.edu.enrollment.service;

import com.edu.enrollment.config.RabbitConfig;
import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.rabbitmq.client.Channel;
import org.springframework.amqp.core.Message;
import org.springframework.amqp.rabbit.annotation.RabbitListener;
import org.springframework.stereotype.Component;
import java.nio.charset.StandardCharsets;

@Component
public class SagaReplyListener {
    private final PaidEnrollmentSagaService sagaService;
    private final ObjectMapper objectMapper;

    public SagaReplyListener(PaidEnrollmentSagaService sagaService, ObjectMapper objectMapper) {
        this.sagaService = sagaService; this.objectMapper = objectMapper;
    }

    @RabbitListener(queues = RabbitConfig.SAGA_REPLIES_QUEUE)
    public void onReply(Message message, Channel channel) throws Exception {
        long tag = message.getMessageProperties().getDeliveryTag();
        try {
            JsonNode node = objectMapper.readTree(new String(message.getBody(), StandardCharsets.UTF_8));
            sagaService.handleReply(node);
            channel.basicAck(tag, false);
        } catch (Exception ex) { channel.basicNack(tag, false, false); }
    }
}
""",

    "enrollment/src/main/java/com/edu/enrollment/controller/EnrollmentController.java": """package com.edu.enrollment.controller;

import com.edu.enrollment.domain.OutboxEventEntity;
import com.edu.enrollment.domain.SagaInstanceEntity;
import com.edu.enrollment.domain.SagaState;
import com.edu.enrollment.dto.*;
import com.edu.enrollment.repository.*;
import com.edu.enrollment.security.AuthPrincipal;
import com.edu.enrollment.security.JwtAuthFilter;
import com.edu.enrollment.service.CatalogIntegrationService;
import com.edu.enrollment.service.EnrollmentCommandService;
import com.edu.enrollment.service.OutboxRelayService;
import com.edu.enrollment.service.PaidEnrollmentSagaService;
import io.github.resilience4j.bulkhead.Bulkhead;
import io.github.resilience4j.bulkhead.BulkheadFullException;
import io.github.resilience4j.circuitbreaker.CallNotPermittedException;
import io.github.resilience4j.circuitbreaker.CircuitBreaker;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.validation.Valid;
import org.springframework.http.HttpHeaders;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.reactive.function.client.WebClientRequestException;
import org.springframework.web.reactive.function.client.WebClientResponseException;
import org.springframework.web.server.ResponseStatusException;
import java.util.LinkedHashMap;
import java.util.Map;
import java.util.UUID;
import java.util.concurrent.TimeoutException;

@RestController
@RequestMapping("/api")
public class EnrollmentController {
    private final CatalogIntegrationService catalogService;
    private final EnrollmentCommandService commandService;
    private final PaidEnrollmentSagaService sagaService;
    private final OutboxRelayService relayService;
    private final EnrollmentRepository enrollmentRepository;
    private final IdempotencyRecordRepository idempotencyRepository;
    private final OutboxEventRepository outboxRepository;
    private final SagaInstanceRepository sagaRepository;
    private final SagaTransitionLogRepository logRepository;
    private final SagaProcessedReplyRepository processedReplyRepository;
    private final CircuitBreaker circuitBreaker;
    private final Bulkhead bulkhead;

    public EnrollmentController(CatalogIntegrationService catalogService, EnrollmentCommandService commandService, PaidEnrollmentSagaService sagaService, OutboxRelayService relayService, EnrollmentRepository enrollmentRepository, IdempotencyRecordRepository idempotencyRepository, OutboxEventRepository outboxRepository, SagaInstanceRepository sagaRepository, SagaTransitionLogRepository logRepository, SagaProcessedReplyRepository processedReplyRepository, CircuitBreaker catalogCircuitBreaker, Bulkhead catalogBulkhead) {
        this.catalogService = catalogService; this.commandService = commandService; this.sagaService = sagaService; this.relayService = relayService;
        this.enrollmentRepository = enrollmentRepository; this.idempotencyRepository = idempotencyRepository; this.outboxRepository = outboxRepository;
        this.sagaRepository = sagaRepository; this.logRepository = logRepository; this.processedReplyRepository = processedReplyRepository;
        this.circuitBreaker = catalogCircuitBreaker; this.bulkhead = catalogBulkhead;
    }

    private <T extends Throwable> T findCause(Throwable ex, Class<T> type) {
        Throwable curr = ex;
        while (curr != null) { if (type.isInstance(curr)) return type.cast(curr); curr = curr.getCause() == curr ? null : curr.getCause(); }
        return null;
    }

    private ResponseEntity<ErrorResponse> mapCatalogError(Exception ex, String operation) {
        if (findCause(ex, CallNotPermittedException.class) != null) return ResponseEntity.status(HttpStatus.SERVICE_UNAVAILABLE).body(new ErrorResponse("CIRCUIT_OPEN", "Circuit breaker is OPEN"));
        if (findCause(ex, BulkheadFullException.class) != null) return ResponseEntity.status(HttpStatus.TOO_MANY_REQUESTS).body(new ErrorResponse("BULKHEAD_FULL", "Concurrency limit exceeded"));
        WebClientResponseException resp = findCause(ex, WebClientResponseException.class);
        if (resp != null) return ResponseEntity.status(resp.getStatusCode()).body(new ErrorResponse("CATALOG_HTTP_" + resp.getStatusCode().value(), resp.getMessage()));
        if (findCause(ex, WebClientRequestException.class) != null || findCause(ex, TimeoutException.class) != null) return ResponseEntity.status(HttpStatus.SERVICE_UNAVAILABLE).body(new ErrorResponse("CATALOG_UNAVAILABLE", "Catalog unreachable"));
        return ResponseEntity.status(HttpStatus.SERVICE_UNAVAILABLE).body(new ErrorResponse("CATALOG_UNAVAILABLE", String.valueOf(ex.getMessage())));
    }

    @GetMapping("/enrollment-offers")
    public ResponseEntity<?> getEnrollmentOffer(@RequestParam Long courseId, @RequestParam(defaultValue = "0") long delay, @RequestParam(defaultValue = "0") int statusOverride, @RequestHeader(required = false) String apiVersion, @RequestHeader(HttpHeaders.AUTHORIZATION) String authorization) {
        if (apiVersion == null || (!"1.0".equals(apiVersion) && !"2.0".equals(apiVersion))) return ResponseEntity.status(HttpStatus.BAD_REQUEST).body(new ErrorResponse("INVALID_API_VERSION", "Header API-Version must be 1.0 or 2.0"));
        try {
            if ("1.0".equals(apiVersion)) {
                return ResponseEntity.ok().header("API-Version", "1.0").body(catalogService.fetchCourseOfferV1(courseId, delay, statusOverride, apiVersion, authorization).block());
            } else {
                return ResponseEntity.ok().header("API-Version", "2.0").body(catalogService.fetchCourseOfferV2(courseId, delay, statusOverride, apiVersion, authorization).block());
            }
        } catch (Exception ex) { return mapCatalogError(ex, "enrollment_offer"); }
    }

    @GetMapping("/notification-offers")
    public ResponseEntity<?> getNotificationOffer(@RequestParam Long courseId, @RequestParam(defaultValue = "0") long delay, @RequestHeader(defaultValue = "1.0") String apiVersion, @RequestHeader(HttpHeaders.AUTHORIZATION) String authorization) {
        try { return ResponseEntity.ok(catalogService.fetchNotificationOffer(courseId, delay, apiVersion, authorization).block()); }
        catch (Exception ex) { return mapCatalogError(ex, "notification_offer"); }
    }

    @PostMapping("/enrollments/paid")
    public ResponseEntity<?> createPaidEnrollment(@RequestHeader(required = false) String idempotencyKey, @RequestBody PaidEnrollmentSagaService.StartPaidEnrollmentRequest req, HttpServletRequest request) {
        AuthPrincipal principal = (AuthPrincipal) request.getAttribute(JwtAuthFilter.PRINCIPAL_ATTR);
        if (principal == null) return ResponseEntity.status(HttpStatus.UNAUTHORIZED).body(new ErrorResponse("UNAUTHORIZED", "Missing JWT"));
        if (req.courseId() == null || req.userId() == null) return ResponseEntity.badRequest().body(new ErrorResponse("BAD_REQUEST", "courseId and userId required"));
        if (principal.isStudent() && !req.userId().equals(principal.userId())) return ResponseEntity.status(HttpStatus.FORBIDDEN).body(Map.of("code", "FORBIDDEN_STUDENT_OTHER_USER"));
        else if (!principal.isAdmin() && !principal.isStudent()) return ResponseEntity.status(HttpStatus.FORBIDDEN).body(Map.of("code", "FORBIDDEN_ROLE"));
        try { return ResponseEntity.status(HttpStatus.ACCEPTED).body(sagaService.startPaidEnrollment(idempotencyKey, req)); }
        catch (ResponseStatusException ex) { return ResponseEntity.status(ex.getStatusCode()).body(new ErrorResponse(ex.getStatusCode().toString(), ex.getReason())); }
    }

    @GetMapping("/sagas/{sagaId}")
    public ResponseEntity<?> getSaga(@PathVariable UUID sagaId, HttpServletRequest request) {
        AuthPrincipal principal = (AuthPrincipal) request.getAttribute(JwtAuthFilter.PRINCIPAL_ATTR);
        SagaInstanceEntity entity = sagaService.findEntity(sagaId);
        if (entity == null) return ResponseEntity.status(HttpStatus.NOT_FOUND).body(new ErrorResponse("SAGA_NOT_FOUND", "Saga not found"));
        if (principal != null && principal.isStudent() && !entity.getUserId().equals(principal.userId())) return ResponseEntity.status(HttpStatus.FORBIDDEN).body(new ErrorResponse("FORBIDDEN_NOT_OWNER", "STUDENT can view only their own Saga"));
        return ResponseEntity.ok(sagaService.getSagaDetails(sagaId));
    }

    @PostMapping("/enrollments")
    public ResponseEntity<?> createEnrollment(@RequestHeader(required = false) String idempotencyKey, @Valid @RequestBody CreateEnrollmentRequest request, HttpServletRequest httpRequest) {
        AuthPrincipal principal = (AuthPrincipal) httpRequest.getAttribute(JwtAuthFilter.PRINCIPAL_ATTR);
        if (principal != null && principal.isStudent() && !request.userId().equals(principal.userId())) return ResponseEntity.status(HttpStatus.FORBIDDEN).body(new ErrorResponse("FORBIDDEN_STUDENT_OTHER_USER", "STUDENT can create only for themselves"));
        if (principal != null && principal.isTeacher()) return ResponseEntity.status(HttpStatus.FORBIDDEN).body(new ErrorResponse("FORBIDDEN_ROLE", "TEACHER cannot create student enrollment"));
        try {
            EnrollmentResponse response = commandService.createEnrollment(idempotencyKey, request);
            if (Boolean.TRUE.equals(request.simulateLostResponse())) return ResponseEntity.status(HttpStatus.GATEWAY_TIMEOUT).body(new ErrorResponse("LOST_RESPONSE_SIMULATION", "Data committed"));
            return ResponseEntity.status(HttpStatus.CREATED).body(response);
        } catch (ResponseStatusException ex) { return ResponseEntity.status(ex.getStatusCode()).body(new ErrorResponse(ex.getStatusCode().toString(), ex.getReason())); }
        catch (IllegalStateException ex) { return ResponseEntity.status(HttpStatus.INTERNAL_SERVER_ERROR).body(new ErrorResponse("TX_ROLLED_BACK", ex.getMessage())); }
    }

    @GetMapping("/resilience/status")
    public Map<String, Object> getResilienceStatus() { return Map.of("circuitBreakerState", circuitBreaker.getState().name(), "bulkheadMaxConcurrentCalls", bulkhead.getBulkheadConfig().getMaxConcurrentCalls()); }

    @PostMapping("/resilience/reset")
    public Map<String, Object> resetCircuitBreaker() { circuitBreaker.reset(); return getResilienceStatus(); }

    @PostMapping("/debug/saga-config")
    public Map<String, Object> configureSaga(@RequestParam(required = false) Long paymentTimeoutMs, @RequestParam(required = false) Integer maxCompensationAttempts) {
        sagaService.configure(paymentTimeoutMs, maxCompensationAttempts); return sagaService.configState();
    }

    @PostMapping("/debug/sagas/{sagaId}/replay-command")
    public Map<String, Object> replayCommand(@PathVariable UUID sagaId, @RequestParam String type) { return sagaService.replayCommand(sagaId, type); }

    @PostMapping("/debug/sagas/{sagaId}/replay-reply")
    public Map<String, Object> replayReply(@PathVariable UUID sagaId, @RequestParam String replyType) { return sagaService.replayReply(sagaId, replyType); }

    @PostMapping("/debug/reset-db")
    public Map<String, Object> resetDatabase() {
        outboxRepository.deleteAll(); processedReplyRepository.deleteAll(); logRepository.deleteAll(); sagaRepository.deleteAll(); idempotencyRepository.deleteAll(); enrollmentRepository.deleteAll();
        circuitBreaker.reset(); sagaService.configure(2000L, 3); relayService.setRelayEnabled(true);
        return getStats();
    }

    @GetMapping("/debug/stats")
    public Map<String, Object> getStats() {
        Map<String, Object> res = new LinkedHashMap<>(sagaService.configState());
        res.put("enrollmentsCount", enrollmentRepository.count()); res.put("sagasTotal", sagaRepository.count());
        res.put("sagasConfirmed", sagaRepository.countByState(SagaState.CONFIRMED)); res.put("sagasCancelled", sagaRepository.countByState(SagaState.CANCELLED));
        res.put("sagasManualReview", sagaRepository.countByState(SagaState.MANUAL_REVIEW)); res.put("sagasDebiting", sagaRepository.countByState(SagaState.DEBITING));
        res.put("sagasCompensating", sagaRepository.countByState(SagaState.COMPENSATING));
        res.put("outboxPending", outboxRepository.countByStatus(OutboxEventEntity.Status.PENDING)); res.put("outboxPublished", outboxRepository.countByStatus(OutboxEventEntity.Status.PUBLISHED));
        return res;
    }
}
"""
}

def create_structure():
    print("Создание структуры проекта (Вариант 4 - Уведомления)...")
    for path, content in FILES.items():
        file_path = BASE_DIR / path
        file_path.parent.mkdir(parents=True, exist_ok=True)
        file_path.write_text(content.strip() + "\n", encoding="utf-8")
        print(f"  [+] {path}")
    print("\nГотово! Все файлы созданы.")
    print("Для запуска выполните: docker compose -p lab5 up -d --build")

if __name__ == "__main__":
    create_structure()