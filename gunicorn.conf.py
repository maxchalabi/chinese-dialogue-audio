# /generate and /audio share an in-memory store. Keep them in one process.
# Threads let Gunicorn keep responding while long dialogues await speech.
workers = 1
worker_class = "gthread"
threads = 4
