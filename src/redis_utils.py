import redis

def connect_redis(host='localhost', port=6379, db=0):
    r = redis.Redis(host=host, port=port, db=db)
    try:
        r.ping()
        print("Connected to Redis")
    except redis.ConnectionError:
        print("Could not connect to Redis")
    return r

def store_metadata(r, key, metadata):
    """
    Store metadata in Redis using hset (hmset is deprecated).
    Converts all values to strings to ensure compatibility.
    """
    # Convert all values to strings
    str_metadata = {k: str(v) for k, v in metadata.items()}
    r.hset(key, mapping=str_metadata)

def get_metadata(r, key):
    return r.hgetall(key)

def delete_metadata(r, key):
    r.delete(key)