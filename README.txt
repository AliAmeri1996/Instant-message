This is a Python-based instant messenger application supporting multiple clients, various messaging modes, and file downloading via TCP or UDP protocols.

REQUIREMENTS
------------
- Python 3.13
- Operating System: Windows/macOS/Linux
- Required libraries: socket, threading, sys, os, time (all built-in)

SETUP
-----
1. Ensure server.py and client.py are in the same directory
2. Create a folder named "SharedFiles" in the same directory as server.py
3. Place any files you want to share in the SharedFiles folder
4. (Optional) Set SERVER_SHARED_FILES environment variable to specify a different SharedFiles location


RUNNING THE APPLICATION
-----------------------

1. Start the Server:
   Command: python server.py [port]
   Example: python server.py 12000 ( or anyother number like 5000 or 8000)
   
   The server will start and display:
   - SharedFiles folder location
   - TCP port for chat (12000)
   - UDP file transfer port (12001)
   - TCP file transfer port (12002)

2. Connect Clients (each in a separate terminal):
   Command: python client.py [username] [hostname] [port]
   Example: python client.py Ali 127.0.0.1 12000
   Example: python client.py John 127.0.0.1 12000
   Example: python client.py Sara 127.0.0.1 12000



---------------------

1. CONNECTION FEATURES:
   - When a client connects, all other clients see "[username] has joined"
   - When a client disconnects, all other clients see "[username] has left"
   - Server displays IP address and port of each connecting client
   - Clients receive a welcome message upon connection

2. MESSAGING COMMANDS:

   a) Broadcast (default):
      - Simply type your message and press Enter
      - Message is sent to all other connected clients
      - Example: Hello everyone!

   b) Unicast (private message):
      - Command: /msg [username] [message]
      - Sends a private message to a specific user
      - Example: /msg John Hey, how are you?

   c) Group Messaging:
      - Join a group: /join [groupname]
        Example: /join friends
        
      - Send to group: /groupmsg [groupname] [message]
        Example: /groupmsg friends Hello team!
        
      - Leave a group: /leave [groupname]
        Example: /leave friends

   d) Quit:
      - Command: /quit
      - Disconnects from the server gracefully

3. FILE DOWNLOADING COMMANDS:

   a) List available files:
      - Command: /files
      - Displays all files in the SharedFiles folder with count

   b) Download via TCP:
      - Command: /download [filename]
      - Example: /download test.txt
      - Downloads file using TCP protocol
      - File is saved in a folder named after your username

   c) Download via UDP:
      - Command: /downloadudp [filename]
      - Example: /downloadudp test.txt
      - Downloads file using UDP protocol
      - File is saved in a folder named after your username

   After downloading, the client displays:
   - Filename
   - File size in bytes
   - Save location""",
    new_str="""AVAILABLE COMMANDS
------------------

BASIC MESSAGING:
  Hello everyone!              Send message to all users (broadcast)
  /msg John Hi there          Send private message to John only
  /quit                        Leave the chat

GROUP MESSAGING:
  /join friends                Join group called "friends"
  /groupmsg friends Hello      Send message to "friends" group only
  /leave friends               Leave the "friends" group

FILE DOWNLOADS:
  /files                       Show list of available files
  /download test.txt           Download file using TCP
  /downloadudp test.txt        Download file using UDP

NOTES:
- Downloaded files are saved in a folder with your username
- File size is displayed after each download
- Join/leave notifications are sent to all users automatically"""
)

NOTES
-----
1. All clients must connect to the same server port
2. Multiple clients can connect simultaneously
3. Each client runs in its own terminal window
4. Files downloaded are stored in folders named after each client's username
5. Supported file types: text, images, audio, video (any binary file)
6. TCP downloads use port [main_port + 2]
7. UDP downloads use port [main_port + 1]
8. Server must be running before clients can connect
9. If connection is refused, ensure server is running and port is not in use

TROUBLESHOOTING
---------------
- "Address already in use": Port is occupied, use a different port number
- "Connection refused": Ensure server is running first
- "File not found": Check that the file exists in SharedFiles folder and filename is correct
- No response to commands: Restart both server and client with fresh connections

PROTOCOL DETAILS
----------------
- Chat messaging: TCP on main port
- TCP file downloads: Separate TCP connection on port + 2
- UDP file downloads: UDP on port + 1
- All text encoded in UTF-8
- Files transmitted in binary mode