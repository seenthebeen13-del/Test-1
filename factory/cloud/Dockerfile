# Not built yet: needs an image registry the owner approves. Bakes the deps pod_entry.sh installs at start.
FROM nvidia/cuda:12.4.1-base-ubuntu22.04
ENV DEBIAN_FRONTEND=noninteractive NVIDIA_DRIVER_CAPABILITIES=all PATH=/root/.local/bin:$PATH
RUN apt-get update && apt-get install -y --no-install-recommends git curl ca-certificates ffmpeg libx11-6 libxi6 \
    libxxf86vm1 libxfixes3 libxrender1 libxkbcommon0 libsm6 libice6 libgl1 libegl1 libxext6 libxcb1 libbsd0 \
    && rm -rf /var/lib/apt/lists/*
RUN curl -LsSf https://astral.sh/uv/install.sh | sh \
    && uv venv -p 3.13 /opt/sv \
    && uv pip install --python /opt/sv/bin/python bpy==5.3.0 kokoro-onnx soundfile pyloudnorm numpy pillow scipy pyyaml faster-whisper
RUN mkdir -p /opt/models \
    && curl -fsSL -o /opt/models/kokoro-v1.0.onnx https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx \
    && curl -fsSL -o /opt/models/voices-v1.0.bin https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin
WORKDIR /workspace
