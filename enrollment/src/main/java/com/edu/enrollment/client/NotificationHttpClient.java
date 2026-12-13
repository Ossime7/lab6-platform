package com.edu.enrollment.client;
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
