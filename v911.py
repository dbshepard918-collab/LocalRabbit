lines_9_11 = [
"LSBJbWFnZXMgc2hvdWxkIGJlIHJlc2l6ZWQgdG8gcmVkdWNlIGxhdGVuY3kgKG1heCA1MTItNzY0",
"cHggcmVjb21tZW5kZWQpCi0gVGhlIE9sbGFtYSBBUEkgZ2VuZXJhdGUgZW5kcG9pbnQgYWNjZXB0",
"cyBpbWFnZXMgYXMgYmFzZTY0IHN0cmluZ3MgaW4gYXJyYXkgZm9ybWF0CgppbXBvcnQgb3MKaW1w",
]
attempt = ''.join(lines_9_11)
actual = open('temp_part1.txt').read()[608:836]
print(f"Len: {len(attempt)}, Match: {attempt == actual}")
if attempt != actual:
    for i,(a,b) in enumerate(zip(attempt, actual)):
        if a != b:
            print(f"  pos {i+608}: got '{a}' exp '{b}'")
