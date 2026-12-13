package com.edu.enrollment.config;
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
