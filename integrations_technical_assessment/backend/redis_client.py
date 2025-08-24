import os
import asyncio
import redis.asyncio as redis

redis_host = os.environ.get('REDIS_HOST', 'localhost')
redis_port = int(os.environ.get('REDIS_PORT', 6379))

redis_client = redis.Redis(host=redis_host, port=redis_port, db=0, decode_responses=True)

async def add_key_value_redis(key, value, expire=None):
    await redis_client.set(key, value)
    print(f"Set key: {key} with value: {value}")
    if expire:
        await redis_client.expire(key, expire)

async def get_value_redis(key):
    value = await redis_client.get(key)
    print(f"Retrieved key: {key} with value: {value}")
    return value

async def delete_key_redis(key):
    print(f"Deleting key: {key}")
    await redis_client.delete(key)

async def main():
    print("PING:", await redis_client.ping()) 
    await add_key_value_redis("foo", "bar", expire=30)
    val = await get_value_redis("foo")
    print("Value:", val)
    await delete_key_redis("foo")

if __name__ == "__main__":
    asyncio.run(main())
