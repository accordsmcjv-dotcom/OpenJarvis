# SHIVAM Smart Clipboard Assistant

## What it does

The Android chat input can read clipboard text after the user taps the Clipboard control. The assistant then identifies the most likely content type and offers relevant next-step prompts.

Supported content hints:
- Web link: prepare a request to explain the linked page.
- Email address: prepare an email-writing prompt.
- Indian phone number: prepare a number-formatting prompt; it does not place a call.
- Source code: offer code explanation and code-review prompts.
- General text: offer key-point and task extraction.

Existing clipboard actions remain available: summarize, translate to Marathi, draft a reply, create a task, and create a reminder.

## Privacy and safety

- Clipboard access is user-initiated; there is no background clipboard polling or automatic monitoring.
- Clipboard text is not automatically sent, emailed, called, or saved by the detection helper.
- The user chooses an action and sends the resulting prompt like an ordinary chat message.
- Detection is heuristic and may label ambiguous text as general text.
- Clipboard content remains in the current input component state; the feature does not create a clipboard history.
