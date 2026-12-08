"""使用 Streamlit 與 MediaPipe Tasks 偵測圖片中的人體骨架。"""

from __future__ import annotations

import io
import shutil
import urllib.error
import urllib.request
from pathlib import Path

import mediapipe as mp
import numpy as np
import streamlit as st
from PIL import Image, ImageDraw, ImageOps, UnidentifiedImageError
from mediapipe.tasks import python
from mediapipe.tasks.python import vision


MODEL_URL = (
    "https://storage.googleapis.com/mediapipe-models/pose_landmarker/"
    "pose_landmarker_full/float16/1/pose_landmarker_full.task"
)
MODEL_PATH = Path.home() / ".cache" / "mediapipe" / "pose_landmarker_full.task"
SUPPORTED_IMAGE_TYPES = ["jpg", "jpeg", "png", "webp", "bmp", "tif", "tiff"]
MIN_LANDMARK_VISIBILITY = 0.5

# MediaPipe Pose Landmarker 的 33 個 landmark 連線；使用 Tasks API，
# 不依賴新版 MediaPipe 已移除的 mp.solutions 繪圖工具。
POSE_CONNECTIONS = (
    # 臉部
    (0, 1), (1, 2), (2, 3), (3, 7),
    (0, 4), (4, 5), (5, 6), (6, 8), (9, 10),
    # 上半身與手臂
    (11, 12), (11, 13), (13, 15), (15, 17), (15, 19), (15, 21), (17, 19),
    (12, 14), (14, 16), (16, 18), (16, 20), (16, 22), (18, 20),
    # 軀幹與腿部
    (11, 23), (12, 24), (23, 24), (23, 25), (24, 26),
    (25, 27), (26, 28), (27, 29), (28, 30),
    (29, 31), (30, 32), (27, 31), (28, 32),
)


def _ensure_model_file() -> Path:
    """若本機尚無模型，從 MediaPipe 官方模型庫下載。"""
    if MODEL_PATH.is_file() and MODEL_PATH.stat().st_size > 0:
        return MODEL_PATH

    MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = MODEL_PATH.with_name(f"{MODEL_PATH.name}.download")

    try:
        with urllib.request.urlopen(MODEL_URL, timeout=120) as response:
            with temporary_path.open("wb") as model_file:
                shutil.copyfileobj(response, model_file)

        if temporary_path.stat().st_size == 0:
            raise OSError("下載到空的模型檔。")

        temporary_path.replace(MODEL_PATH)
    except (OSError, urllib.error.URLError) as error:
        temporary_path.unlink(missing_ok=True)
        raise RuntimeError(
            "無法下載 MediaPipe 人體模型。請確認網路可以連線至 "
            "storage.googleapis.com，然後重新載入頁面。"
        ) from error

    return MODEL_PATH


@st.cache_resource(show_spinner=False)
def _get_pose_landmarker() -> vision.PoseLandmarker:
    """建立並快取 MediaPipe Tasks 的人體骨架偵測器。"""
    options = vision.PoseLandmarkerOptions(
        base_options=python.BaseOptions(model_asset_path=str(_ensure_model_file())),
        running_mode=vision.RunningMode.IMAGE,
        num_poses=1,
        min_pose_detection_confidence=0.5,
        min_pose_presence_confidence=0.5,
        min_tracking_confidence=0.5,
    )
    return vision.PoseLandmarker.create_from_options(options)


def _is_visible(landmark: object) -> bool:
    visibility = getattr(landmark, "visibility", None)
    return visibility is None or visibility >= MIN_LANDMARK_VISIBILITY


def _draw_pose(image: Image.Image, landmarks: list) -> None:
    """將一個人體的 landmark 與骨架連線畫到圖片上。"""
    width, height = image.size
    draw = ImageDraw.Draw(image)
    line_width = max(2, min(width, height) // 300)
    joint_radius = max(3, line_width + 1)
    outline_color = "#102A43"
    skeleton_color = "#00E676"
    joint_color = "#FFCA28"

    points: dict[int, tuple[int, int]] = {}
    for index, landmark in enumerate(landmarks):
        if not _is_visible(landmark):
            continue
        x = round(float(landmark.x) * (width - 1))
        y = round(float(landmark.y) * (height - 1))
        points[index] = (min(max(x, 0), width - 1), min(max(y, 0), height - 1))

    for start_index, end_index in POSE_CONNECTIONS:
        if start_index not in points or end_index not in points:
            continue
        start_point = points[start_index]
        end_point = points[end_index]
        draw.line(
            (start_point, end_point),
            fill=outline_color,
            width=line_width + 2,
        )
        draw.line(
            (start_point, end_point),
            fill=skeleton_color,
            width=line_width,
        )

    for x, y in points.values():
        draw.ellipse(
            (
                x - joint_radius - 1,
                y - joint_radius - 1,
                x + joint_radius + 1,
                y + joint_radius + 1,
            ),
            fill=outline_color,
        )
        draw.ellipse(
            (x - joint_radius, y - joint_radius, x + joint_radius, y + joint_radius),
            fill=joint_color,
        )


def detect_pose(image: Image.Image) -> tuple[Image.Image, int]:
    """偵測圖片中的人體，回傳骨架疊圖與偵測到的人數。"""
    rgb_image = image.convert("RGB")
    image_array = np.array(rgb_image, dtype=np.uint8)
    mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=image_array)
    result = _get_pose_landmarker().detect(mp_image)

    annotated_image = rgb_image.copy()
    poses = result.pose_landmarks or []
    for pose_landmarks in poses:
        _draw_pose(annotated_image, pose_landmarks)

    return annotated_image, len(poses)


def _read_uploaded_image(uploaded_file) -> Image.Image:
    with Image.open(io.BytesIO(uploaded_file.getvalue())) as opened_image:
        return ImageOps.exif_transpose(opened_image).convert("RGB")


def main() -> None:
    st.set_page_config(
        page_title="人體骨架偵測",
        page_icon="🧍",
        layout="wide",
    )

    st.title("人體骨架偵測")
    st.caption("載入一張圖片，使用 MediaPipe Pose Landmarker 偵測並疊加人體骨架。")

    uploaded_file = st.file_uploader(
        "載入圖片",
        type=SUPPORTED_IMAGE_TYPES,
        help="選擇一張 JPG、PNG、WebP、BMP 或 TIFF 圖片。",
    )

    original_image = None
    annotated_image = None
    pose_count = 0
    image_error = None
    detection_error = None

    if uploaded_file is not None:
        try:
            original_image = _read_uploaded_image(uploaded_file)
        except (
            UnidentifiedImageError,
            Image.DecompressionBombError,
            OSError,
            ValueError,
        ) as error:
            image_error = f"無法讀取這張圖片：{error}"

        if original_image is not None:
            try:
                with st.spinner("正在載入模型並偵測人體骨架…"):
                    annotated_image, pose_count = detect_pose(original_image)
            except Exception as error:
                detection_error = f"人體骨架偵測失敗：{error}"
                annotated_image = original_image.copy()

    st.divider()
    st.subheader("圖片展示")
    left_column, right_column = st.columns(2, gap="large")

    with left_column:
        st.markdown("#### 使用者載入的圖片")
        if original_image is not None:
            st.image(original_image, caption=uploaded_file.name, width="stretch")
        else:
            st.info("請按上方「載入圖片」並選擇一張圖片。")

    with right_column:
        st.markdown("#### 人體骨架偵測結果")
        if annotated_image is not None:
            st.image(annotated_image, caption="原圖與人體骨架疊圖", width="stretch")
        else:
            st.info("載入圖片後，骨架疊圖會顯示在這裡。")

    if image_error:
        st.error(image_error)
    elif detection_error:
        st.error(detection_error)
    elif original_image is not None and pose_count == 0:
        st.warning("未偵測到人體骨架；右側目前顯示原圖。")
    elif original_image is not None:
        st.success(f"完成：偵測到 {pose_count} 個人體。")


if __name__ == "__main__":
    main()
