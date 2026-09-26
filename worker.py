import os

from redis import Redis
from rq import Queue, Worker


def main():
    connection = Redis.from_url(os.getenv("REDIS_URL", "redis://localhost:6379/0"))
    queue = Queue(os.getenv("IMAGE_QUEUE_NAME", "image-processing"), connection=connection)
    Worker([queue], connection=connection).work()


if __name__ == "__main__":
    main()