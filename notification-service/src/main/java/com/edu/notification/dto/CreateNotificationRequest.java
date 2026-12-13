package com.edu.notification.dto;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;
public record CreateNotificationRequest(@NotNull Long userId, @NotNull Long courseId, @NotBlank String message) {}
