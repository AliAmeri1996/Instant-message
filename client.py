import socket
import sys
import threading
import os
import time

# Flag to pause receive thread during downloads
receiving_enabled = True

def receive_messages(client_socket):
    """Continuously receive and display messages from server"""
    global receiving_enabled
    while True:
        try:
            if receiving_enabled:
                message = client_socket.recv(1024).decode('utf-8')
                if message:
                    # Don't print FILESIZE messages - let download function handle them
                    if not message.startswith("FILESIZE:"):
                        print(f"\n{message}")
                        print("> ", end="", flush=True)
            else:
                time.sleep(0.1)
        except:
            break

def download_file_tcp(filename, username, server_host, tcp_file_port):
    """Download a file via TCP on separate port"""
    try:
        # Create new TCP socket for file transfer
        file_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        file_socket.connect((server_host, tcp_file_port))
        
        # Send filename
        file_socket.send(filename.encode('utf-8'))
        
        # Receive file size
        response = file_socket.recv(1024).decode('utf-8')
        
        if response.startswith("ERROR:"):
            print(f"\n{response}")
            file_socket.close()
            return
        
        if not response.startswith("FILESIZE:"):
            print(f"\nUnexpected response: {response}")
            file_socket.close()
            return
            
        file_size = int(response.split(":")[1])
        
        # Send acknowledgment
        file_socket.send("ACK".encode('utf-8'))
        
        # Receive file data
        file_data = b""
        remaining = file_size
        
        while remaining > 0:
            chunk = file_socket.recv(min(4096, remaining))
            if not chunk:
                break
            file_data += chunk
            remaining -= len(chunk)
        
        # Create user folder
        if not os.path.exists(username):
            os.makedirs(username)
        
        # Save file
        filepath = os.path.join(username, filename)
        with open(filepath, 'wb') as f:
            f.write(file_data)
        
        print(f"\nFile downloaded via TCP: {filename}")
        print(f"File size: {file_size} bytes")
        print(f"Saved to: {filepath}")
        
        file_socket.close()
            
    except Exception as e:
        print(f"\nError downloading file via TCP: {str(e)}")
def download_file_udp(filename, username, server_host, udp_port):
    """Download a file via UDP"""
    try:
        # Create UDP socket
        udp_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        udp_socket.settimeout(5)  # 5 second timeout
        
        # Send filename request
        udp_socket.sendto(filename.encode('utf-8'), (server_host, udp_port))
        
        # Receive file size
        data, _ = udp_socket.recvfrom(1024)
        response = data.decode('utf-8')
        
        if response.startswith("ERROR:"):
            print(f"\n{response}")
            return
        
        if not response.startswith("FILESIZE:"):
            print(f"\nUnexpected response: {response}")
            return
            
        file_size = int(response.split(":")[1])
        
        # Receive file chunks
        chunks = {}
        while True:
            data, _ = udp_socket.recvfrom(2048)
            
            if data == b"END":
                break
                
            if data.startswith(b"CHUNK:"):
                # Parse: CHUNK:num:data
                parts = data.split(b":", 2)
                chunk_num = int(parts[1])
                chunk_data = parts[2]
                chunks[chunk_num] = chunk_data
        
        # Reassemble file
        file_data = b""
        for i in sorted(chunks.keys()):
            file_data += chunks[i]
        
        # Create user folder
        if not os.path.exists(username):
            os.makedirs(username)
        
        # Save file
        filepath = os.path.join(username, filename)
        with open(filepath, 'wb') as f:
            f.write(file_data)
        
        print(f"\nFile downloaded via UDP: {filename}")
        print(f"File size: {file_size} bytes")
        print(f"Saved to: {filepath}")
        
        udp_socket.close()
            
    except Exception as e:
        print(f"\nError downloading file via UDP: {str(e)}")
def main():
    global receiving_enabled
    
    if len(sys.argv) != 4:
        print("Usage: python client.py [username] [hostname] [port]")
        sys.exit(1)
    
    username = sys.argv[1]
    hostname = sys.argv[2]
    port = int(sys.argv[3])
    
    # Connect to server
    client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    client_socket.connect((hostname, port))
    
    # Send username
    client_socket.send(username.encode('utf-8'))
    
    # Receive welcome message
    welcome_message = client_socket.recv(1024).decode('utf-8')
    print(welcome_message)
    
    # Start thread to receive messages
    receive_thread = threading.Thread(target=receive_messages, args=(client_socket,))
    receive_thread.daemon = True
    receive_thread.start()
    
    # Input loop
    while True:
        message = input("> ")
        if message.lower() == "/quit":
            print("Leaving chat...")
            break
        
        # Check if it's a download command
        if message.startswith("/download "):
          filename = message.split(" ", 1)[1]
          tcp_file_port = port + 2  # TCP file port is main port + 2
          download_file_tcp(filename, username, hostname, tcp_file_port)


        # Check if it's a UDP download command 
        elif message.startswith("/downloadudp "):
          filename = message.split(" ", 1)[1]
          udp_port = port + 1  # UDP port is TCP port + 1
          download_file_udp(filename, username, hostname, udp_port)
        else:
            # Send regular message
            client_socket.send(message.encode('utf-8'))
    
    client_socket.close()

if __name__ == "__main__":
    main()