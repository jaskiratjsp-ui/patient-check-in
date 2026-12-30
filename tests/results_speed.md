# Speed of voice mode

**1. Recording to words: typical 1.0 s, slowest 12.3 s**

**2. Send to next question, read by code: typical 0.0 s, slowest 0.0 s**

**2. Send to next question, read by AI: typical 2.0 s, slowest 10.5 s**

Measured in the chat code. The browser adds a little.

| Said | 1. Recording to words (s) | 2. Send to next question (s) | Read by | Gemini wrote |
|---|---|---|---|---|
| Pretty good today. | 12.3 | no result: gemini-3.5-flash-lite: InternalServerError 503 | | |
| Maybe a three. | no result: gemini-3.5-flash-lite: InternalServerError 503 | | | |
| It's bad. | 0.9 | 2.0 | AI | It's bad. |
| About seven hours. | 1.1 | 0.0 | code | about 7 hours |
| No. | 0.9 | 0.0 | code | No. |
| My knee is a bit stiff. | 0.9 | 1.1 | AI | My knee is a bit stiff. |
| Not great, not terrible. | 4.7 | 10.5 | AI | not great, not terrible |
