import os
import json
import time
import threading
from flask import Flask, render_template, request, jsonify, send_from_directory
from dotenv import load_dotenv
import replicate
import requests

load_dotenv()

app = Flask(__name__)

# In-memory store for generation jobs
jobs = {}

# Available models optimized for different aesthetics
MODELS = {
    "minimax-video": {
        "id": "minimax/video-01-live",
        "name": "Minimax Video-01-Live",
        "description": "고품질 시네마틱 영상 생성. 몽환적/기괴한 분위기에 적합.",
        "input_key": "prompt",
        "extra_params": {},
    },
    "wan-video": {
        "id": "wavespeedai/wan-2.1-t2v-480p",
        "name": "Wan 2.1 Text-to-Video",
        "description": "빠른 텍스트-투-비디오 생성. 추상적 비주얼에 강점.",
        "input_key": "prompt",
        "extra_params": {},
    },
    "hunyuan-video": {
        "id": "tencent/hunyuan-video",
        "name": "Hunyuan Video",
        "description": "텐센트의 고품질 비디오 모델. 다양한 스타일 표현 가능.",
        "input_key": "prompt",
        "extra_params": {},
    },
}

# Style presets matching the user's described aesthetic
STYLE_PRESETS = {
    "dreamlike-horror": {
        "name": "몽환적 공포",
        "name_en": "Dreamlike Horror",
        "description": "꿈 속에서 길을 잃은 듯한 기괴하고 음산한 분위기",
        "suffix": ", dreamlike surreal atmosphere, eerie unsettling mood, distorted reality, dark cinematic lighting, horror aesthetics, liminal space, fog and shadows, non-euclidean geometry, uncanny valley, 4K quality",
    },
    "abstract-decay": {
        "name": "추상적 와해",
        "name_en": "Abstract Decay",
        "description": "형태가 와해되고 비논리적으로 변형되는 추상 영상",
        "suffix": ", abstract disintegration, melting forms, glitch art, organic decay, non-logical transformation, surrealist cinema, dark abstract expressionism, fluid morphing shapes, cinematic grain, 4K quality",
    },
    "cinematic-surreal": {
        "name": "시네마틱 초현실",
        "name_en": "Cinematic Surreal",
        "description": "영화적 촬영 기법의 초현실적 비주얼",
        "suffix": ", cinematic surrealism, slow camera movement, dramatic lighting, otherworldly landscape, David Lynch aesthetic, Tarkovsky atmosphere, haunting beauty, ethereal glow, film grain, anamorphic lens, 4K quality",
    },
    "organic-nightmare": {
        "name": "유기적 악몽",
        "name_en": "Organic Nightmare",
        "description": "유기적 형태의 비정형적 악몽 같은 세계",
        "suffix": ", organic nightmarish forms, biological horror, Giger-inspired, pulsating textures, amorphous shapes, dark biomechanical, visceral atmosphere, bioluminescence in darkness, macro cinematography, 4K quality",
    },
    "void-meditation": {
        "name": "공허 명상",
        "name_en": "Void Meditation",
        "description": "무한한 어둠 속 명상적이고 미니멀한 음산함",
        "suffix": ", vast emptiness, minimal dark meditation, single light source in void, cosmic horror, infinite darkness, slow hypnotic movement, ambient atmosphere, contemplative dread, monochrome with subtle color, 4K quality",
    },
    "none": {
        "name": "프리셋 없음",
        "name_en": "No Preset",
        "description": "스타일 프리셋 없이 직접 프롬프트만 사용",
        "suffix": "",
    },
}


def generate_video_async(job_id, model_key, prompt, style_key):
    """Background thread to generate video via Replicate API."""
    try:
        jobs[job_id]["status"] = "processing"

        model_config = MODELS[model_key]
        style = STYLE_PRESETS.get(style_key, STYLE_PRESETS["none"])

        full_prompt = prompt + style["suffix"]

        input_params = {model_config["input_key"]: full_prompt}
        input_params.update(model_config["extra_params"])

        jobs[job_id]["full_prompt"] = full_prompt

        output = replicate.run(model_config["id"], input=input_params)

        # Handle different output formats from Replicate
        video_url = None
        if isinstance(output, str):
            video_url = output
        elif hasattr(output, "url"):
            video_url = output.url
        elif isinstance(output, list) and len(output) > 0:
            first = output[0]
            if isinstance(first, str):
                video_url = first
            elif hasattr(first, "url"):
                video_url = first.url
        elif hasattr(output, "__iter__"):
            # Some models return iterators
            for item in output:
                if isinstance(item, str):
                    video_url = item
                elif hasattr(item, "url"):
                    video_url = item.url
                break

        if video_url:
            # Download video to local storage
            filename = f"{job_id}.mp4"
            filepath = os.path.join("generated", filename)
            response = requests.get(video_url, timeout=300)
            with open(filepath, "wb") as f:
                f.write(response.content)

            jobs[job_id]["status"] = "completed"
            jobs[job_id]["video_url"] = f"/video/{filename}"
            jobs[job_id]["remote_url"] = video_url
        else:
            jobs[job_id]["status"] = "error"
            jobs[job_id]["error"] = "비디오 URL을 가져올 수 없습니다. 모델 출력 형식을 확인하세요."

    except replicate.exceptions.ReplicateError as e:
        jobs[job_id]["status"] = "error"
        jobs[job_id]["error"] = f"Replicate API 오류: {str(e)}"
    except Exception as e:
        jobs[job_id]["status"] = "error"
        jobs[job_id]["error"] = f"오류 발생: {str(e)}"


@app.route("/")
def index():
    return render_template(
        "index.html", models=MODELS, style_presets=STYLE_PRESETS
    )


@app.route("/generate", methods=["POST"])
def generate():
    data = request.json
    prompt = data.get("prompt", "").strip()
    model_key = data.get("model", "minimax-video")
    style_key = data.get("style", "dreamlike-horror")

    if not prompt:
        return jsonify({"error": "프롬프트를 입력해주세요."}), 400

    if model_key not in MODELS:
        return jsonify({"error": "잘못된 모델 선택입니다."}), 400

    if not os.getenv("REPLICATE_API_TOKEN"):
        return jsonify({"error": "REPLICATE_API_TOKEN이 설정되지 않았습니다. .env 파일을 확인하세요."}), 500

    job_id = f"job_{int(time.time() * 1000)}"
    jobs[job_id] = {
        "status": "queued",
        "prompt": prompt,
        "model": model_key,
        "style": style_key,
        "created_at": time.time(),
    }

    thread = threading.Thread(
        target=generate_video_async,
        args=(job_id, model_key, prompt, style_key),
    )
    thread.daemon = True
    thread.start()

    return jsonify({"job_id": job_id, "status": "queued"})


@app.route("/status/<job_id>")
def status(job_id):
    job = jobs.get(job_id)
    if not job:
        return jsonify({"error": "작업을 찾을 수 없습니다."}), 404
    return jsonify(job)


@app.route("/video/<filename>")
def serve_video(filename):
    return send_from_directory("generated", filename)


@app.route("/presets")
def get_presets():
    return jsonify(STYLE_PRESETS)


if __name__ == "__main__":
    os.makedirs("generated", exist_ok=True)
    app.run(debug=True, port=5000)
