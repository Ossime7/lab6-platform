package com.edu.enrollment.dto;
import java.math.BigDecimal;
public record CourseOfferResponse(Long courseId, String title, BigDecimal price) {}
