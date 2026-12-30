// SPDX-License-Identifier: GPL-3.0-only
// The only input is 16 kHz mono signed PCM on stdin. No audio is returned.
#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sherpa-onnx/c-api/c-api.h>

enum { CHUNK = 800, HISTORY = 4800, RATE = 16000, WAKE_GATE = 128 };

// Lift quiet speech only in the detector. Taper the gain to unity at
// full scale to keep louder samples in range without clipping.
static float detector_sample(int16_t pcm) {
    const float x = pcm / 32768.f;
    const float gain = 6.f;
    return gain * x / (1.f + (gain - 1.f) * fabsf(x));
}

static int match(const SherpaOnnxKeywordSpotter *kws, const SherpaOnnxOnlineStream *stream,
                 const float *samples, int count) {
    SherpaOnnxOnlineStreamAcceptWaveform(stream, RATE, samples, count);
    while (SherpaOnnxIsKeywordStreamReady(kws, stream)) {
        SherpaOnnxDecodeKeywordStream(kws, stream);
        const SherpaOnnxKeywordResult *r = SherpaOnnxGetKeywordResult(kws, stream);
        if (!r) continue;
        const int found = r->keyword && strcmp(r->keyword, "aster") == 0 &&
                          r->count == 4 && r->timestamps && r->timestamps[3] - r->timestamps[0] < 1.65f;
        SherpaOnnxDestroyKeywordResult(r);
        if (found) return 1;
    }
    return 0;
}

int main(void) {
    SherpaOnnxKeywordSpotterConfig config = {0};
    config.feat_config.sample_rate = 16000;
    config.feat_config.feature_dim = 80;
    config.model_config.transducer.encoder = "encoder.onnx";
    config.model_config.transducer.decoder = "decoder.onnx";
    config.model_config.transducer.joiner = "joiner.onnx";
    config.model_config.tokens = "tokens.txt";
    config.model_config.provider = "cpu";
    config.model_config.num_threads = 1;
    config.max_active_paths = 4;
    config.num_trailing_blanks = 2;
    // Accept less confident matches while reducing the decoder's bias
    // toward turning similar speech into the keyword.
    config.keywords_score = 1.9f;
    config.keywords_threshold = 0.285f;
    // GigaSpeech BPE encoding of HEY ASTER. Match the complete phrase only.
    config.keywords_buf = "▁HE Y ▁AS TER @aster\n";
    config.keywords_buf_size = strlen(config.keywords_buf);
    const SherpaOnnxKeywordSpotter *kws = SherpaOnnxCreateKeywordSpotter(&config);
    if (!kws) return 1;
    // Sleep through silence. Keep only a short in-memory lead-in for soft
    // consonants and discard all detector state after an utterance.
    const SherpaOnnxOnlineStream *streams[2] = {NULL, NULL};
    float buffer[HISTORY + CHUNK] = {0};
    int16_t pcm[CHUNK];
    int started = 0, hit = 0, quiet = 0;
    while (!hit && fread(pcm, sizeof(*pcm), CHUNK, stdin) == CHUNK) {
        if (!started) {
            puts("listening");
            fflush(stdout);
            started = 1;
        }
        int first = CHUNK;
        for (int i = 0; i < CHUNK; i++) {
            buffer[HISTORY + i] = detector_sample(pcm[i]);
            // Gate on the original signal, before boosting soft sounds.
            if (first == CHUNK && (pcm[i] > WAKE_GATE || pcm[i] < -WAKE_GATE)) first = i;
        }
        if (first < CHUNK) quiet = 0;
        else if (quiet < 24) quiet++;
        for (int i = 0; i < 2 && !hit; i++) {
            int offset = HISTORY;
            if (!streams[i]) {
                if (first == CHUNK) continue;
                streams[i] = SherpaOnnxCreateKeywordStream(kws);
                if (!streams[i]) return 1;
                // Stagger the model's frame boundaries across pronunciations.
                offset = first + (i == 0 ? 100 : 600);
            }
            hit = match(kws, streams[i], buffer + offset, HISTORY + CHUNK - offset);
            if (quiet == 24) {
                SherpaOnnxDestroyOnlineStream(streams[i]);
                streams[i] = NULL;
            }
        }
        memmove(buffer, buffer + CHUNK, HISTORY * sizeof(float));
    }
    for (int i = 0; i < 2; i++)
        if (streams[i]) SherpaOnnxDestroyOnlineStream(streams[i]);
    SherpaOnnxDestroyKeywordSpotter(kws);
    if (hit) puts("wake");
    return ferror(stdin) ? 1 : 0;
}
