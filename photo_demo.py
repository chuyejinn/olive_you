import csv
from pathlib import Path


def _demo_file(project_dir, filename):
    # 팀이 CSV를 루트에 두거나 data 폴더로 옮겨도 읽을 수 있습니다.
    for folder in (project_dir / "data", project_dir):
        path = folder / filename
        if path.is_file():
            return path
    return None


def s6_csv_path(project_dir):
    """기존 피부 지표 그래프와 패턴 분석에 사용하는 S6 CSV입니다."""
    return _demo_file(project_dir, "photo_demo_S6.csv")


def _local_demo_image(project_dir, reference):
    # CSV의 경로를 그대로 노출하지 않고 프로젝트 내 데모 이미지 폴더로 제한합니다.
    if not reference:
        return None
    image_root = project_dir / "images" / "photo_demo"
    if image_root.resolve() != image_root:
        return None

    image_path = (project_dir / reference).resolve()
    if not image_path.is_relative_to(image_root):
        return None
    if image_path.suffix.lower() not in {".png", ".jpg", ".jpeg", ".webp"}:
        return None
    return image_path if image_path.is_file() else None


def load_s6_photo_history(project_dir):
    """날짜별 데모 이미지와 누락 상태를 Gradio에서 쓰는 값으로 반환합니다."""
    project_dir = Path(project_dir).resolve()
    log_path = _demo_file(project_dir, "daily_skin_log.csv")
    if log_path is None:
        return [], "S6 사진 기록을 찾을 수 없어요."

    gallery = []
    summary = ["### S6 사진 기록"]
    with log_path.open(encoding="utf-8-sig", newline="") as log:
        for row in csv.DictReader(log):
            if row.get("scenario_id") != "S6":
                continue

            day = f"{row['day_number']}일차 · {row['date']}"
            if row.get("photo_available") != "1":
                summary.append(f"- {day} · 촬영 기록 없음")
                continue

            available = []
            for field, label in (("face_image", "정면"), ("closeup_image", "근접")):
                image = _local_demo_image(project_dir, row.get(field))
                if image is not None:
                    gallery.append((str(image), f"{day} · {label}"))
                    available.append(label)

            photos = ", ".join(available) if available else "사진 파일 미포함"
            summary.append(f"- {day} · {photos}")

    return gallery, "\n".join(summary)
