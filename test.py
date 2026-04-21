#!/usr/bin/env python3
"""
Interleaved-connection test for the Jewel HTTP server.

Start your server first, pointing at a directory that contains file1.html and
file2.html with these exact contents:
    file1.html: <html><body><h1>file1</h1></body></html>
    file2.html: <html><body><h2>file2</h2></body></html>

Then run:
    python3 test.py [port]      # default port: 8080
"""

import socket
import sys
import time

PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8080
IP = "127.0.0.1"

HTML1 = "<html><body><h1>file1</h1></body></html>"
HTML2 = "<html><body><h2>file2</h2></body></html>"
HTML = [HTML1, HTML2]

REQ1 = "GET /file1.html HTTP/1.1\r\n\r\n".encode()
REQ2 = "GET /file2.html HTTP/1.1\r\n\r\n".encode()


def recv_all(s):
    r = ""
    len_to_receive = 0
    total_to_receive = 0
    while True:
        r += s.recv(1024).decode("utf-8")
        if "\r\n\r\n" in r and total_to_receive == 0:
            p = r.find("\r\n\r\n")
            head = r[0:p]
            lines = head.split("\r\n")
            headers = lines[1:]
            for header in headers:
                items = header.split(":")
                if items[0].lower() == "content-length":
                    len_to_receive = int(items[1])
            if len_to_receive == 0:
                print("no content-length header?!")
            total_to_receive = p + 4 + len_to_receive
        if total_to_receive > 0:
            if len(r) == total_to_receive:
                break

    p = r.find("\r\n\r\n")
    return (r[0:p], r[p + 4:])


# Make the first connection; send only one byte — request is incomplete.
s1 = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
s1.connect((IP, PORT))
s1.send(REQ1[0:1])
time.sleep(0.1)

# Open a second connection and send a complete request.
s2 = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
s2.connect((IP, PORT))
s2.send(REQ2)

# Receive s2's response while s1 is still incomplete.
# A server without select() will deadlock here.
head2, body2 = recv_all(s2)

# Now complete the first request and receive its response.
s1.send(REQ1[1:])
head1, body1 = recv_all(s1)

s1.close()
s2.close()

body = [body1.strip(), body2.strip()]
fail = 0
for i in range(2):
    if body[i] != HTML[i]:
        print("HTML{} no match!".format(i + 1))
        print("  got:      {}".format(body[i]))
        print("  expected: {}".format(HTML[i]))
        fail += 1

if fail == 0:
    print("Test Passed.")
else:
    print("FAIL! {}/2 tests passed.".format(2 - fail))
