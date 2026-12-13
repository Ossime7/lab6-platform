package com.edu.enrollment.service;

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
