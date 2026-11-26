package com.platform.chat.exception;

public class AIServiceUnavailableException extends RuntimeException {
    public AIServiceUnavailableException(String message, Throwable cause) {
        super(message, cause);
    }
}