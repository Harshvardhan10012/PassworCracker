from flask import Flask, render_template, request, jsonify, Response
import math, json, time, random, string, threading

app = Flask(__name__)

CHARSETS = {
    "lowercase": (string.ascii_lowercase, 26),
    "uppercase": (string.ascii_uppercase, 26),
    "digits":    (string.digits, 10),
    "symbols":   (string.punctuation, 32),
}

ATTACK_PROFILES = [
    {"id": "online",     "label": "Online throttled",     "rate": 10,    "icon": "◎", "color": "#4ade80"},
    {"id": "gpu_bcrypt", "label": "GPU / bcrypt",         "rate": 1e4,   "icon": "◈", "color": "#facc15"},
    {"id": "gpu_md5",    "label": "GPU / MD5",            "rate": 1e10,  "icon": "◆", "color": "#f97316"},
    {"id": "cluster",    "label": "Nation-state cluster", "rate": 1e14,  "icon": "⬡", "color": "#f43f5e"},
]

def compute_entropy(charset_size, length):
    if charset_size < 2 or length < 1:
        return 0.0
    return length * math.log2(charset_size)

def compute_keyspace(charset_size, length):
    return charset_size ** length

def crack_seconds(charset_size, length, rate):
    ks = compute_keyspace(charset_size, length)
    if rate <= 0:
        return float("inf")
    return ks / (2 * rate)

def format_time(seconds):
    if not math.isfinite(seconds) or seconds > 1e30:
        return "∞ heat death"
    if seconds < 1e-6:  return "< 1 µs"
    if seconds < 1e-3:  return f"{seconds*1e6:.1f} µs"
    if seconds < 1:     return f"{seconds*1000:.1f} ms"
    if seconds < 60:    return f"{seconds:.2f} s"
    if seconds < 3600:  return f"{seconds/60:.1f} min"
    if seconds < 86400: return f"{seconds/3600:.1f} hr"
    yrs = seconds / 31536000
    if yrs < 1:       return f"{seconds/86400:.1f} days"
    if yrs < 1e3:     return f"{yrs:.1f} yrs"
    if yrs < 1e6:     return f"{yrs/1e3:.2f}k yrs"
    if yrs < 1e9:     return f"{yrs/1e6:.2f}M yrs"
    if yrs < 1e12:    return f"{yrs/1e9:.2f}B yrs"
    return "> 1 trillion yrs"

def format_sci(n):
    if n == 0: return "0"
    exp = int(math.floor(math.log10(n))) if n > 0 else 0
    base = n / (10 ** exp)
    return f"{base:.2f} × 10^{exp}"

def strength_info(bits):
    if bits < 28:  return {"label": "Trivial",     "pct": 6,   "color": "#f43f5e"}
    if bits < 40:  return {"label": "Weak",        "pct": 20,  "color": "#fb923c"}
    if bits < 60:  return {"label": "Moderate",    "pct": 42,  "color": "#facc15"}
    if bits < 80:  return {"label": "Strong",      "pct": 68,  "color": "#4ade80"}
    if bits < 120: return {"label": "Very strong", "pct": 86,  "color": "#22d3ee"}
    return              {"label": "Fortress",      "pct": 100, "color": "#a78bfa"}

@app.route("/")
def index():
    return render_template("index.html", profiles=ATTACK_PROFILES)

@app.route("/api/analyze", methods=["POST"])
def analyze():
    data = request.json
    password   = data.get("password", "")
    selected   = data.get("charsets", {})
    custom_rate= float(data.get("customRate", 0) or 0)

    charset_size = sum(CHARSETS[k][1] for k, v in selected.items() if v) or 1
    length = len(password) or 1

    bits = compute_entropy(charset_size, length)
    ks   = compute_keyspace(charset_size, length)
    st   = strength_info(bits)

    crack_times = []
    for p in ATTACK_PROFILES:
        rate = custom_rate if custom_rate > 0 else p["rate"]
        crack_times.append({
            "id":    p["id"],
            "label": p["label"],
            "icon":  p["icon"],
            "color": p["color"],
            "rate":  p["rate"],
            "time":  format_time(crack_seconds(charset_size, length, rate)),
        })

    return jsonify({
        "length":      length,
        "charsetSize": charset_size,
        "entropy":     round(bits, 2),
        "keyspace":    format_sci(ks),
        "strength":    st,
        "crackTimes":  crack_times,
    })

@app.route("/api/bruteforce/stream")
def bruteforce_stream():
    password    = request.args.get("password", "test")
    charsets_s  = request.args.get("charsets", "lowercase")
    custom_rate = float(request.args.get("customRate", 0) or 0)

    selected_sets = charsets_s.split(",")
    charset_size  = sum(CHARSETS[k][1] for k in selected_sets if k in CHARSETS) or 1
    length        = len(password) or 1
    rate          = custom_rate if custom_rate > 0 else 1e10
    total_ks      = compute_keyspace(charset_size, length)
    total_time    = crack_seconds(charset_size, length, rate)

    def generate():
        all_chars = "".join(CHARSETS[k][0] for k in selected_sets if k in CHARSETS) or string.ascii_lowercase
        steps = 55

        yield "data: " + json.dumps({'type':'init','msg':f'[INIT] Target length: {length} chars | charset: {charset_size}'}) + "\n\n"
        time.sleep(0.05)
        yield "data: " + json.dumps({'type':'init','msg':f'[INIT] Keyspace: {format_sci(total_ks)} combinations'}) + "\n\n"
        time.sleep(0.05)
        yield "data: " + json.dumps({'type':'init','msg':f'[INIT] Rate: {rate:.0e}/s | Est. 50% time: {format_time(total_time)}'}) + "\n\n"
        time.sleep(0.05)
        yield f"data: {json.dumps({'type':'divider','msg':'─'*50})}\n\n"

        for i in range(steps):
            progress = (i + 1) / steps
            guesses  = int(progress * total_ks)
            sample   = "".join(random.choices(all_chars, k=length))

            if random.random() < 0.5:
                try_msg = '[TRY] "' + sample + '" — no match'
                yield "data: " + json.dumps({'type':'try','msg':try_msg}) + "\n\n"

            yield f"data: {json.dumps({'type':'progress','progress':round(progress,4),'guesses':format_sci(guesses),'totalTime':format_time(total_time)})}\n\n"
            time.sleep(0.12)

        yield f"data: {json.dumps({'type':'divider','msg':'─'*50})}\n\n"
        done_msg = f'[DONE] Exhausted keyspace after {format_time(total_time)}'
        yield "data: " + json.dumps({'type':'done','msg':done_msg,'found':True,'password':password}) + "\n\n"
        yield f"data: {json.dumps({'type':'end'})}\n\n"

    return Response(generate(), mimetype="text/event-stream",
                    headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})

@app.route("/api/wordlist", methods=["POST"])
def wordlist_attack():
    data     = request.json
    password = data.get("password", "")
    words_raw= data.get("wordlist", "")
    words    = [w.strip() for w in words_raw.splitlines() if w.strip()]

    log = []
    found = False
    log.append({"type": "init",  "msg": f"[DICT] Loaded {len(words)} entries"})
    log.append({"type": "init",  "msg": f"[DICT] Target: \"{password}\""})
    log.append({"type": "divider","msg": "─"*50})

    for i, word in enumerate(words):
        if word == password:
            log.append({"type": "hit", "msg": f"[HIT!] \"{word}\" matched at entry #{i+1}/{len(words)}"})
            found = True
            break
        else:
            if i < 8 or i == len(words) - 1:
                log.append({"type": "try", "msg": f"[TRY] \"{word}\" — no match"})
            elif i == 8:
                log.append({"type": "dim", "msg": f"  ... {len(words)-9} more entries ..."})

    log.append({"type": "divider", "msg": "─"*50})
    if found:
        log.append({"type": "done", "msg": f"[DONE] Password cracked via dictionary!", "found": True})
    else:
        log.append({"type": "done", "msg": f"[DONE] Not found in {len(words)} entries.", "found": False})

    return jsonify({"log": log, "found": found, "total": len(words)})

if __name__ == "__main__":
    app.run(debug=True, port=5000)