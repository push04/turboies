"""Probe which Gemini models work with the key in .env (never prints the key). Usage: python -I src/gemini_probe.py"""
import base64, json, struct, time, urllib.request, urllib.error
env = dict(l.strip().split('=', 1) for l in open('.env', encoding='utf-8') if '=' in l and not l.startswith('#'))
K = env['GEMINI_API_KEY']; B = 'https://generativelanguage.googleapis.com/v1beta/models/'
def call(model, body, method='generateContent'):
    r = urllib.request.Request(f'{B}{model}:{method}', data=json.dumps(body).encode(), headers={'x-goog-api-key': K, 'Content-Type': 'application/json'})
    t = time.time()
    try:
        d = json.load(urllib.request.urlopen(r, timeout=90)); return True, d, time.time() - t
    except urllib.error.HTTPError as e:
        try: m = json.loads(e.read())['error']['message'][:110]
        except Exception: m = str(e.code)
        return False, f'{e.code} {m}', time.time() - t
    except Exception as e: return False, str(e)[:100], time.time() - t
txt = lambda d: d['candidates'][0]['content']['parts'][0].get('text', '').strip()
Q = 'In a Carnot cycle, hot reservoir 600 K and cold reservoir 300 K. What is the efficiency? Answer with the number only.'
print('--- text models'); 
for m in ['gemini-2.5-flash', 'gemini-2.5-flash-lite', 'gemini-3.5-flash', 'gemini-3.1-flash-lite', 'gemini-3.8-flash', 'gemini-flash-latest', 'gemini-2.5-pro', 'gemma-4-26b-a4b-it']:
    ok, d, s = call(m, {'contents': [{'parts': [{'text': Q}]}], 'generationConfig': {'maxOutputTokens': 200}})
    print(f'{m:28} {"OK " if ok else "ERR"} {s:5.1f}s', (txt(d)[:40].replace('\n', ' ') if ok else d))
print('--- image / OCR (question crop)')
img = base64.b64encode(open('question_bank/crops/ESE-2010-P2-Q005.png', 'rb').read()).decode()
for m in ['gemini-2.5-flash', 'gemini-3.5-flash', 'gemini-3.1-flash-lite']:
    ok, d, s = call(m, {'contents': [{'parts': [{'inline_data': {'mime_type': 'image/png', 'data': img}}, {'text': 'Transcribe this exam question exactly: question number, stem, options (A)-(D). Plain text only.'}]}]})
    print(f'{m:28} {"OK " if ok else "ERR"} {s:5.1f}s', (txt(d)[:230].replace('\n', ' | ') if ok else d))
print('--- text to speech')
pcm = None
for m in ['gemini-2.5-flash-preview-tts', 'gemini-3.1-flash-tts-preview', 'gemini-3.8-flash-tts', 'gemini-2.5-pro-preview-tts']:
    ok, d, s = call(m, {'contents': [{'parts': [{'text': 'Say calmly: The efficiency of a Carnot engine depends only on the two reservoir temperatures.'}]}],
                        'generationConfig': {'responseModalities': ['AUDIO'], 'speechConfig': {'voiceConfig': {'prebuiltVoiceConfig': {'voiceName': 'Kore'}}}}})
    if ok:
        try:
            part = d['candidates'][0]['content']['parts'][0]['inlineData']; pcm = base64.b64decode(part['data']); print(f'{m:28} OK  {s:5.1f}s {len(pcm)//48000}s audio {part["mimeType"]}')
        except Exception as e: print(f'{m:28} OK? no audio', str(d)[:100])
    else: print(f'{m:28} ERR {s:5.1f}s {d}')
print('--- speech to text (round trip of the TTS audio)')
if pcm:
    wav = b'RIFF' + struct.pack('<I', 36 + len(pcm)) + b'WAVEfmt ' + struct.pack('<IHHIIHH', 16, 1, 1, 24000, 48000, 2, 16) + b'data' + struct.pack('<I', len(pcm)) + pcm
    a = base64.b64encode(wav).decode()
    for m in ['gemini-3.5-transcribe', 'gemini-transcribe-1', 'gemini-2.5-flash', 'gemini-3.5-flash']:
        ok, d, s = call(m, {'contents': [{'parts': [{'inline_data': {'mime_type': 'audio/wav', 'data': a}}, {'text': 'Transcribe this audio.'}]}]})
        print(f'{m:28} {"OK " if ok else "ERR"} {s:5.1f}s', (txt(d)[:90] if ok else d))
print('--- embeddings')
for m in ['gemini-embedding-001', 'gemini-embedding-2', 'gemini-embedding-2-preview']:
    ok, d, s = call(m, {'content': {'parts': [{'text': 'entropy of an ideal gas'}]}}, 'embedContent')
    print(f'{m:28} {"OK " if ok else "ERR"} {s:5.1f}s', (f'dim={len(d["embedding"]["values"])}' if ok else d))
print('--- live (audio chat) models are listed: gemini-2.5-flash-native-audio-latest, gemini-3.1-flash-live-preview, gemini-3.8-live (WebSocket; tested in the app)')
