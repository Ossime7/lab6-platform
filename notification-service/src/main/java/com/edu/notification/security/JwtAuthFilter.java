package com.edu.notification.security;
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
