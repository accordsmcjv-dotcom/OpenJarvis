# SHIVAM ElevenLabs TTS service

This is a separate, minimal speech-only service. It does not run or mount the OpenJarvis personal-data backend.

## Railway setup

Set the Railway service **Root Directory** to `/railway-tts`. Deploy using the included Dockerfile.

Add these Railway Variables (never commit their values):
- `ELEVENLABS_API_KEY`: the ElevenLabs API key
- `TTS_PROXY_TOKEN`: a newly generated long random token
- `ELEVENLABS_VOICE_ID`: `sY45IbgHsqwL3lqU9fLk`
- `PORT`: leave unset; Railway supplies it

The service listens on `0.0.0.0:$PORT`.
Health check: `/health`
Speech endpoint: `POST /v1/speech/synthesize`, JSON body `{"text":"..." }`, header `Authorization: Bearer <TTS_PROXY_TOKEN>`.

Do not put the ElevenLabs API key in the Android app or in Git.
The proxy token is also a client credential; a token embedded in an APK can be extracted. Before shipping a public APK, add user-bound authentication or a short-lived token exchange rather than relying on a permanent embedded token.
