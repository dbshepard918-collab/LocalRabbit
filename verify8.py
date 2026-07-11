import hashlib
# My attempt at the content based on what I read from terminal
lines = [
"IiIiCmNvcmUvdmlzaW9uLnB5IC0gVmlzaW9uIGFuZCB0ZXh0IG1vZGVsIHF1ZXJpZXMgdmlhIE9s",
"bGFtYQoKUHJvdmlkZXMgYmFzZTY0IGVuY29kaW5nIHV0aWxpdGllcyBhbmQgdmlzaW9uIG1vZGVs",
"IGludGVncmF0aW9uIGZvciB0aGUKTG9jYWxSYWJiaXQgcHJvamVjdC4gU3VwcG9ydHMgYm90aCBm",
"aWxlLWJhc2VkIGFuZCBpbi1tZW1vcnkgaW1hZ2UgZW5jb2RpbmcKZm9yIHRoZSBPbGxhbWEgbGxh",
"dmEgdmlzaW9uIHBpcGVsaW5lLgoKQmFzZWQgb24gcmVzZWFyY2ggZnJvbSBHb29nbGUgQUksIEdp",
"dEh1YiwgYW5kIGxsYXZhIGRvY3VtZW50YXRpb246Ci0gSW1hZ2VzIG11c3QgYmUgYmFzZTY0IGVu",
"Y29kZWQgKG5vIGRhdGEgVVJJIHByZWZpeCkgZm9yIE9sbGFtYSBBUEkKLSBQTkcvSlBFRyBmb3Jt",
"YXRzIGFyZSBzdXBwb3J0ZWQ7IEpQRUcgaXMgcHJlZmVycmVkIGZvciBzbWFsbGVyIHBheWxvYWQK",
]
attempt = ''.join(lines)
actual = open('temp_part1.txt').read()[:len(attempt)]
print(f"Attempt len: {len(attempt)}")
print(f"Match: {attempt == actual}")
if attempt != actual:
    for i,(a,b) in enumerate(zip(attempt, actual)):
        if a != b:
            print(f"  Diff at pos {i}: got '{a}' expected '{b}' (context: ...{actual[max(0,i-3):i+4]}...)")
