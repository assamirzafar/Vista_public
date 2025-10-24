VISTA - Sprint 1 prototype
Run:
  docker compose up --build -d
  docker exec -it vista_app bash
Inside container:
  python indexer.py --video /data/videos/test.mp4
  python search.py --query "person in red shirt"
  python report.py
