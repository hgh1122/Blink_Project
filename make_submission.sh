#!/bin/bash
# 제출용 폴더(blink_monitor/)와 zip 만들기: bash make_submission.sh
set -e
S=submit/blink_monitor; rm -rf submit; mkdir -p $S/{src,models,samples,eval,train,labels/grid,docs}
cp main.py requirements.txt $S/; cp README_submit.txt $S/README.txt
cp src/*.py $S/src/; cp models/face_landmarker.task models/eye_cnn.keras $S/models/
cp samples/grid_s1_demo.mp4 $S/samples/; cp eval/*.py $S/eval/; cp train/*.py $S/train/
cp labels/grid/*.json $S/labels/grid/; cp docs/results.md docs/devlog.md docs/references.md $S/docs/
(cd submit && zip -qr blink_monitor_submit.zip blink_monitor) && echo "submit/blink_monitor_submit.zip"
