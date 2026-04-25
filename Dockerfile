FROM python:3.12-slim

RUN apt-get update && apt-get install -y \
    ffmpeg \
    fonts-noto \
    libsndfile1 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /opt/vidcreate

COPY requirements.txt .
RUN pip install -r requirements.txt

COPY vidcreate.py .

# Web UI (Flask backend + single-page frontend)
COPY web/api.py ./web/api.py
COPY web/index.html ./web/index.html
RUN mkdir -p /opt/vidcreate/web/jobs

# Batch shell scripts
COPY food_batch.sh .
COPY lagos_batch.sh .
COPY surf_batch.sh .
COPY surf_batch_rude.sh .
COPY cornish_towns_batch.sh .
COPY organize_cats.sh .
COPY cats_countdown_batch.sh .
COPY cats_generic_batch.sh .
COPY cats_overnight_batch.sh .
COPY cats_youtube_ambient.sh .
COPY cats_youtube_narrated.sh .
COPY cats_youtube_breeds.sh .
RUN sed -i 's/\r//' /opt/vidcreate/food_batch.sh /opt/vidcreate/lagos_batch.sh /opt/vidcreate/surf_batch.sh /opt/vidcreate/surf_batch_rude.sh /opt/vidcreate/cornish_towns_batch.sh /opt/vidcreate/organize_cats.sh /opt/vidcreate/cats_countdown_batch.sh /opt/vidcreate/cats_generic_batch.sh /opt/vidcreate/cats_overnight_batch.sh /opt/vidcreate/cats_youtube_ambient.sh /opt/vidcreate/cats_youtube_narrated.sh /opt/vidcreate/cats_youtube_breeds.sh \
    && chmod +x /opt/vidcreate/food_batch.sh /opt/vidcreate/lagos_batch.sh /opt/vidcreate/surf_batch.sh /opt/vidcreate/surf_batch_rude.sh /opt/vidcreate/cornish_towns_batch.sh /opt/vidcreate/organize_cats.sh /opt/vidcreate/cats_countdown_batch.sh /opt/vidcreate/cats_generic_batch.sh /opt/vidcreate/cats_overnight_batch.sh /opt/vidcreate/cats_youtube_ambient.sh /opt/vidcreate/cats_youtube_narrated.sh /opt/vidcreate/cats_youtube_breeds.sh

# Default: run vidcreate.py CLI. Override with `--entrypoint python3` and CMD `web/api.py` to run the web UI.
EXPOSE 5060
ENTRYPOINT ["/usr/local/bin/python3", "/opt/vidcreate/vidcreate.py"]
