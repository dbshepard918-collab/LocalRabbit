lines = [
"LSBJbWFnZXMgc2hvdWxkIGJlIHJlc2l6ZWQgdG8gcmVkdWNlIGxhdGVuY3kgKG1heCA1MTItNzY0",
"cHggcmVjb21tZW5kZWQpCi0gVGhlIE9sbGFtYSAvYXBpL2dlbmVyYXRlIGVuZHBvaW50IGFjY2Vw",
"dHMgaW1hZ2VzIGFzIGJhc2U2NCBzdHJpbmdzIGluIGFycmF5CiIiIgppbXBvcnQgb3MKaW1wb3J0",
"IGpzb24KaW1wb3J0IGJhc2U2NAppbXBvcnQgcmVxdWVzdHMKaW1wb3J0IHJlCmZyb20gaW8gaW1w",
"b3J0IEJ5dGVzSU8KCk9MTEFNQV9VUkwgPSBvcy5lbnZpcm9uLmdldCgnT0xMQU1BX1VSTCcsICdo",
"dHRwOi8vbG9jYWxob3N0OjExNDM0JykKCgojID09PT09PT09PT09PT09PT09PT09PT09PT09PT09",
"PT09PT09PT09PT09PT09PT09PT09PT09PQojIEJhc2U2NCBFbmNvZGluZyBVdGlsaXRpZXMKIyA9",
"PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09",
]
attempt = ''.join(lines)
actual = open('temp_part1.txt').read()[608:1216]
print(f"Len: {len(attempt)}, Expected: 608, Match: {attempt == actual}")
if attempt != actual:
    diffs = [(i,a,b) for i,(a,b) in enumerate(zip(attempt,actual)) if a!=b]
    print(f"Diffs: {len(diffs)}")
    for i,a,b in diffs[:10]:
        print(f"  pos {i+608}: got '{a}' exp '{b}'")
