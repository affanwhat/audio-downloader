import os
import random
import re
import subprocess
import ffmpeg
from tqdm import tqdm


def get_time_in_seconds(time_str):
    """Converts HH:MM:SS.microseconds format to total seconds."""
    parts = time_str.split(":")
    if len(parts) == 3:
        return float(parts[0]) * 3600 + float(parts[1]) * 60 + float(parts[2])
    return 0.0


def find_video_file(input_dir="./input"):
    """Finds the first supported video file inside the target directory."""
    if not os.path.exists(input_dir):
        return None

    valid_extensions = (".mp4", ".mkv", ".mov", ".avi", ".webm", ".flv", ".m4v")
    files = os.listdir(input_dir)
    
    for file in files:
        if file.lower().endswith(valid_extensions):
            return os.path.join(input_dir, file)
            
    return None


def find_existing_image(input_dir="./input"):
    """Finds the first supported cover image file inside the target directory."""
    if not os.path.exists(input_dir):
        return None

    valid_extensions = (".jpg", ".jpeg", ".png", ".webp")
    files = os.listdir(input_dir)
    
    for file in files:
        if file.lower().endswith(valid_extensions):
            return os.path.join(input_dir, file)
            
    return None


def process_video(video_path=None, output_dir="./output"):
    # Step 0: Find video in ./input if none provided explicitly
    if not video_path:
        video_path = find_video_file("./input")

    if not video_path or not os.path.exists(video_path):
        raise FileNotFoundError("No valid video file found in './input' directory.")

    os.makedirs(output_dir, exist_ok=True)

    base_filename = os.path.splitext(os.path.basename(video_path))[0]
    temp_cover = os.path.join(output_dir, f"{base_filename}_temp_cover.jpg")

    # --- Step 1: Probe Source Audio Metadata ---
    print(f"--- Step 1: Reading Source Metadata [{os.path.basename(video_path)}] ---")
    probe = None
    try:
        probe = ffmpeg.probe(video_path)
    except ffmpeg.Error as e:
        print(f"Error probing video: {e}")

    audio_stream = None
    if probe:
        for stream in probe.get("streams", []):
            if stream.get("codec_type") == "audio":
                audio_stream = stream
                break

    duration = 0.0
    if probe and "format" in probe and "duration" in probe["format"]:
        duration = float(probe["format"]["duration"])

    codec = "UNKNOWN"
    if audio_stream:
        codec = audio_stream.get("codec_name", "unknown").lower()
        sample_rate = audio_stream.get("sample_rate", "Unknown")
        channels = audio_stream.get("channels", "Unknown")
        bit_rate = audio_stream.get("bit_rate")

        bitrate_str = (
            f"{int(bit_rate) // 1000} kbps" if bit_rate and bit_rate.isdigit() else "Variable/Unknown"
        )

        print("Original Source Audio:")
        print(f"  • Codec:       {codec.upper()}")
        print(f"  • Bitrate:     {bitrate_str}")
        print(f"  • Sample Rate: {sample_rate} Hz")
        print(f"  • Channels:    {channels}\n")
    else:
        print("No audio stream detected in video!")
        return

    # Automatically set optimal container extension for stream copy
    # AAC audio extracts cleanly into .m4a; all other codecs use universal .mka
    out_ext = ".m4a" if codec == "aac" else ".mka"
    output_audio = os.path.join(output_dir, f"{base_filename}{out_ext}")

    # --- Step 2: Resolve the Image ---
    print("--- Step 2: Resolving Cover Image ---")
    cover_source = None

    # Priority 1: Any standalone image file in the input directory
    video_dir = os.path.dirname(video_path) if video_path else "./input"
    existing_image = find_existing_image(video_dir)
    if existing_image:
        print(f"✓ Found standalone image file: {existing_image}")
        cover_source = existing_image

    # Priority 2: Extract embedded artwork if present inside the video
    if not cover_source and probe:
        for stream in probe.get("streams", []):
            if (
                stream.get("codec_type") == "video"
                and stream.get("disposition", {}).get("attached_pic") == 1
            ):
                try:
                    (
                        ffmpeg.input(video_path)
                        .output(temp_cover, map="0:v", c="copy")
                        .overwrite_output()
                        .run(quiet=True)
                    )
                    cover_source = temp_cover
                    print("✓ Extracted embedded thumbnail from video")
                    break
                except ffmpeg.Error:
                    pass

    # Priority 3: Fallback to random screencap
    if not cover_source:
        print("No image found. Capturing random screencap...")
        random_time = random.uniform(1.0, max(1.0, duration - 1.0)) if duration > 2 else 0.0
        try:
            (
                ffmpeg.input(video_path, ss=random_time)
                .output(temp_cover, vframes=1)
                .overwrite_output()
                .run(quiet=True)
            )
            cover_source = temp_cover
            print(f"✓ Captured screencap at {random_time:.2f}s")
        except ffmpeg.Error as e:
            print(f"Error capturing screencap: {e}")

    # --- Step 3: Stream-Copy Audio (0% Quality Loss) & Attach Image ---
    print("\n--- Step 3: Extracting Raw Audio (Stream Copy) + Image ---")

    cmd = [
        "ffmpeg",
        "-y",
        "-i", video_path,
        "-i", cover_source,
        "-map", "0:a",         # Exact audio stream from video
        "-map", "1:0",         # Resolved cover image
        "-c:a", "copy",        # PURE DIRECT STREAM COPY (Zero re-encoding)
        "-c:v", "mjpeg",
        "-disposition:v", "attached_pic",
        "-progress", "pipe:1",
        "-nostats",
        output_audio,
    ]

    process = subprocess.Popen(
        cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, universal_newlines=True
    )

    pbar = tqdm(
        total=int(duration),
        unit="sec",
        desc="Copying Stream",
        bar_format="{l_bar}{bar}| {n_fmt}/{total_fmt} sec [{elapsed}<{remaining}]",
    )

    pattern = re.compile(r"out_time=(\d+:\d+:\d+\.\d+)")
    last_processed = 0

    while True:
        line = process.stdout.readline()
        if not line:
            if process.poll() is not None:
                break
            continue

        match = pattern.search(line)
        if match:
            current_time = get_time_in_seconds(match.group(1))
            update_delta = int(current_time) - last_processed
            if update_delta > 0:
                pbar.update(update_delta)
                last_processed = int(current_time)

    process.wait()
    pbar.n = int(duration)
    pbar.refresh()
    pbar.close()

    # Clean up temporary screencap image if created
    if cover_source == temp_cover and os.path.exists(temp_cover):
        os.remove(temp_cover)

    print(f"\n✓ Complete! Untouched audio + cover saved to: {output_audio}")


if __name__ == "__main__":
    process_video()