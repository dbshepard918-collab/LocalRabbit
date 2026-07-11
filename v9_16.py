lines = [
"LSBJbWFnZXMgc2hvdWxkIGJlIHJlc2l6ZWQgdG8gcmVkdWNlIGxhdGVuY3kgKG1heCA1MTItNzY0",
"cHggcmVjb21tZW5kZWQpCi0gVGhlIE9sbGFtYSBBUEkgZ2VuZXJhdGUgZW5kcG9pbnQgYWNjZXB0",
"cyBpbWFnZXMgYXMgYmFzZTY0IHN0cmluZ3MgaW4gYXJyYXkgZm9ybWF0CgppbXBvcnQgb3MKaW1w",
"b3J0IGpzb24KaW1wb3J0IGJhc2U2NAppbXBvcnQgcmVxdWVzdHMKaW1wb3J0IHJlCmZyb20gaW8g",
"aW1wb3J0IEJ5dGVzSU8KCk9MTEFNQV9VUkwgPSBvcy5lbnZpcm9uLmdldCgnT0xMQU1BX1VSTCcs",
"ICdodHRwOi8vbG9jYWxob3N0OjExNDM0JykKCgojID09PT09PT09PT09PT09PT09PT09PT09PT09PT",
"09PT09PT09PT09PT09PT09PT09PT09PT09PQojIEJhc2U2NCBFbmNvZGluZyBVdGlsaXRpZXMKIyA9",
"PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09",
]
attempt = ''.join(lines)
actual = open('temp_part1.txt').read()[608:1216]
print(f"Attempt len: {len(attempt)}, Match: {attempt == actual}")
if attempt != actual:
    for i,(a,b) in enumerate(zip(attempt, actual)):
        if a != b:
            print(f"  pos {i+608}: got '{a}' exp '{b}'")
