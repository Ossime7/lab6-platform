package com.edu.enrollment.security;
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
