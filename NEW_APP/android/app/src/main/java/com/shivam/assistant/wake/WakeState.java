package com.shivam.assistant.wake;

/** Fresh state vocabulary for the independent SHIVAM wake subsystem. */
public enum WakeState {
    OFF, PERMISSION_REQUIRED, STARTING, MODEL_REQUIRED, LISTENING,
    COMMAND_CAPTURE, RESPONSE, ERROR
}
