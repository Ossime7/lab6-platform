package com.edu.enrollment.dto;
import java.math.BigDecimal;
public record EnrollmentOfferV2Response(Long courseId, String title, BigDecimal price, NotificationOfferResponse notificationOffer, boolean notificationAvailable) {}
