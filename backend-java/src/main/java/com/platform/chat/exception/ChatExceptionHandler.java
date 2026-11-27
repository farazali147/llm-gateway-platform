package com.platform.chat.exception;

import com.platform.chat.ChatController;
import com.platform.chat.dto.ChatErrorResponse;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.MethodArgumentNotValidException;
import org.springframework.web.bind.annotation.ExceptionHandler;
import org.springframework.web.bind.annotation.RestControllerAdvice;

@RestControllerAdvice(assignableTypes = ChatController.class)
public class ChatExceptionHandler {

    @ExceptionHandler(MethodArgumentNotValidException.class)
    public ResponseEntity<ChatErrorResponse> handleValidation(MethodArgumentNotValidException ex) {
        return ResponseEntity.status(HttpStatus.BAD_REQUEST)
                .body(new ChatErrorResponse("INVALID_REQUEST", "Request failed validation"));
    }

    @ExceptionHandler(AIServiceUnavailableException.class)
    public ResponseEntity<ChatErrorResponse> handleUnavailable(AIServiceUnavailableException ex) {
        return ResponseEntity.status(HttpStatus.SERVICE_UNAVAILABLE)
                .body(new ChatErrorResponse("AI_SERVICE_UNAVAILABLE", "AI service is currently unavailable"));
    }

    @ExceptionHandler(AIServiceTimeoutException.class)
    public ResponseEntity<ChatErrorResponse> handleTimeout(AIServiceTimeoutException ex) {
        return ResponseEntity.status(HttpStatus.GATEWAY_TIMEOUT)
                .body(new ChatErrorResponse("AI_SERVICE_TIMEOUT", "AI service request timed out"));
    }

    @ExceptionHandler(AIServiceException.class)
    public ResponseEntity<ChatErrorResponse> handleAIServiceError(AIServiceException ex) {
        return ResponseEntity.status(HttpStatus.INTERNAL_SERVER_ERROR)
                .body(new ChatErrorResponse("AI_SERVICE_ERROR", "AI service failed to produce an answer"));
    }
}