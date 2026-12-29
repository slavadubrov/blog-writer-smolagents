# Blog Series Roadmap

## Topic: Caching in Python

## Goal
Show backend developers when a cache helps and how to keep its answers correct.

## Planned Posts

### 1. When a cache helps

Time a slow function first. Add functools.lru_cache and time it again. End with a function that a cache makes slower, and explain why.

### 2. When to expire it

Show a cached answer that is out of date. Compare three ways to prevent it: a time limit, a version number in the key, and a delete after each write.
