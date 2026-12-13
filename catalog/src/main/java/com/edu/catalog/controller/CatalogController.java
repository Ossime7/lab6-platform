package com.edu.catalog.controller;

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
    public ResponseEntity<?> getOffer(@PathVariable Long id, @RequestParam(defaultValue = "0") long delayMs, @RequestParam(defaultValue = "0") int statusOverride, @RequestHeader(name = "API-Version", defaultValue = "1.0") String apiVersion) throws InterruptedException {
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
    public ResponseEntity<?> getNotificationTemplate(@PathVariable Long id, @RequestHeader(name = "API-Version", defaultValue = "1.0") String apiVersion) {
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
