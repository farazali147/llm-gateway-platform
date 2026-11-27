package com.platform.chat.exception;

public class AIServiceTimeoutException extends AIServiceException {
    public AIServiceTimeoutException(String message, Throwable cause) {
        super(message, cause);
    }
}
