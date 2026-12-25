for i in 0 1 2 3; do ../ven/bin/python comp.py $((i*339)) $((i*339+339)) p$i.mp4 & done; wait
for i in 0 1 2 3; do echo "file p$i.mp4"; done > l.txt
ffmpeg -y -loglevel error -f concat -safe 0 -i l.txt -i mix.wav -c:v copy -c:a aac -b:a 192k -shortest -movflags +faststart di-kota-ini.mp4
ffprobe -v error -show_entries stream=codec_name,width,height,nb_frames,duration -of compact di-kota-ini.mp4; ls -la di-kota-ini.mp4
ffmpeg -hide_banner -i di-kota-ini.mp4 -af ebur128=peak=true -vf blackdetect=d=0.05 -f null - 2>&1 | grep -E " I:|Peak:|black_start" | tail -3
ffmpeg -y -loglevel error -ss 46.3 -i di-kota-ini.mp4 -vf "fps=6,scale=200:-1,tile=10x2" -frames:v 1 s2.png
