package com.edu.enrollment.client;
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
