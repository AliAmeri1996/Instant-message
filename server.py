import socket
import threading
import sys
import os
import time

# Dictionary to store all connected clients
clients = {}  # Format: {username: client_socket}
clients_lock = threading.Lock()  # To prevent threading issues

# Dictionary to store groups
groups = {}  # Format: {group_name: [list of usernames]}
groups_lock = threading.Lock()

def broadcast_message(message, exclude_username=None):
    """Send a message to all connected clients, optionally excluding one"""
    with clients_lock:
        for username, client_socket in clients.items():
            if username != exclude_username:  # Don't send to the excluded user
                try:
                    client_socket.send(message.encode('utf-8'))
                except:
                    pass  # If sending fails, skip this client

def remove_client(username):
    """Remove a client from the dictionary and broadcast they left"""
    with clients_lock:
        if username in clients:
            del clients[username]
    
    # Broadcast to all remaining clients
    leave_message = f"[{username}] has left"
    broadcast_message(leave_message)


def join_group(username, group_name):
    """Add a user to a group, create group if it doesn't exist"""
    with groups_lock:
        if group_name not in groups:
            groups[group_name] = []  # Create new group
        if username not in groups[group_name]:
            groups[group_name].append(username)

def leave_group(username, group_name):
    """Remove a user from a group"""
    with groups_lock:
        if group_name in groups and username in groups[group_name]:
            groups[group_name].remove(username)
            # Delete group if empty
            if len(groups[group_name]) == 0:
                del groups[group_name]

def send_to_group(sender_username, group_name, message):
    """Send a message to all members of a group"""
    with groups_lock:
        if group_name in groups:
            members = groups[group_name]
            formatted_msg = f"{sender_username} (group {group_name}): {message}"
            with clients_lock:
                for member in members:
                    if member != sender_username and member in clients:
                        try:
                            clients[member].send(formatted_msg.encode('utf-8'))
                        except:
                            pass


def handle_udp_downloads(udp_socket, shared_files_path):
    """Handle UDP file download requests"""
    while True:
        try:
            # Receive filename request
            data, client_address = udp_socket.recvfrom(1024)
            filename = data.decode('utf-8')
            
            filepath = os.path.join(shared_files_path, filename)
            
            # Check if file exists
            if os.path.exists(filepath):
                # Get file size
                file_size = os.path.getsize(filepath)
                
                # Send file size first
                udp_socket.sendto(f"FILESIZE:{file_size}".encode('utf-8'), client_address)
                
                # Read and send file in chunks
                with open(filepath, 'rb') as f:
                    chunk_num = 0
                    while True:
                        chunk = f.read(1024)  # UDP packets should be small
                        if not chunk:
                            break
                        # Send chunk with sequence number
                        udp_socket.sendto(f"CHUNK:{chunk_num}:".encode('utf-8') + chunk, client_address)
                        chunk_num += 1
                        time.sleep(0.001)  # Small delay between packets
                
                # Send end marker
                udp_socket.sendto(b"END", client_address)
            else:
                error_msg = f"ERROR:File not found"
                udp_socket.sendto(error_msg.encode('utf-8'), client_address)
                
        except Exception as e:
            print(f"UDP download error: {str(e)}")

def handle_tcp_file_transfers(tcp_file_socket, shared_files_path):
    """Handle TCP file download requests on separate port"""
    while True:
        try:
            # Accept file transfer connection
            client_socket, address = tcp_file_socket.accept()
            
            # Receive filename
            filename = client_socket.recv(1024).decode('utf-8')
            filepath = os.path.join(shared_files_path, filename)
            
            # Check if file exists
            if os.path.exists(filepath):
                # Get file size
                file_size = os.path.getsize(filepath)
                
                # Send file size
                client_socket.send(f"FILESIZE:{file_size}".encode('utf-8'))
                
                # Wait for acknowledgment
                ack = client_socket.recv(1024).decode('utf-8')
                
                if ack == "ACK":
                    # Send file content
                    with open(filepath, 'rb') as f:
                        file_data = f.read()
                        client_socket.sendall(file_data)
            else:
                error_msg = "ERROR:File not found"
                client_socket.send(error_msg.encode('utf-8'))
            
            client_socket.close()
            
        except Exception as e:
            print(f"TCP file transfer error: {str(e)}")


def handle_client(client_socket, address,shared_files_path,udp_port):
    username = client_socket.recv(1024).decode('utf-8')
    print(f"{username} connected from {address[0]}:{address[1]}")

     # Add this client to the dictionary, the new client
    with clients_lock:
        clients[username] = client_socket

    welcome_message = f"Welcome to the group chat!,{username}"
    client_socket.send(welcome_message.encode('utf-8'))

     # Broadcast to all OTHER clients that this user joined
    join_message = f"[{username}] has joined"
    broadcast_message(join_message, exclude_username=username)


    # Keep connection open (listen for messages/commands)
    try:
        while True:
            data = client_socket.recv(1024).decode('utf-8')
            if not data:  # Client disconnected
                break

            if data.startswith("/msg "):
            # Parse: /msg [target_username] [message]
              parts = data.split(" ", 2)  # Split into 3 parts max
              if len(parts) >= 3:
                target_username = parts[1]
                message_text = parts[2]
                
                # Send to specific user
                with clients_lock:
                    if target_username in clients:
                        unicast_msg = f"{username} (private): {message_text}"
                        clients[target_username].send(unicast_msg.encode('utf-8'))
                    else:
                        # User not found
                        error_msg = f"User '{target_username}' not found"
                        client_socket.send(error_msg.encode('utf-8'))
            # Check for join group command
            elif data.startswith("/join "):
               parts = data.split(" ", 1)
               if len(parts) == 2:
                 group_name = parts[1]
                 join_group(username, group_name)
                 confirm_msg = f"You joined group '{group_name}'"
                 client_socket.send(confirm_msg.encode('utf-8'))
        
        # Check for leave group command
            elif data.startswith("/leave "):
              parts = data.split(" ", 1)
              if len(parts) == 2:
                 group_name = parts[1]
                 leave_group(username, group_name)
                 confirm_msg = f"You left group '{group_name}'"
                 client_socket.send(confirm_msg.encode('utf-8'))

        
        
        # Check for group message command
            elif data.startswith("/groupmsg "):
              parts = data.split(" ", 2)
              if len(parts) >= 3:
                 group_name = parts[1]
                 message_text = parts[2]
                 send_to_group(username, group_name, message_text)

            # Check for UDP port request
            elif data == "/udpport":
                # Actually, let's just hardcode the response for now
                response = "UDP download available. Use /downloadudp [filename]"
                client_socket.send(response.encode('utf-8'))



            # Check for list files command
            elif data == "/files":
              try:
                  # Get list of files in SharedFiles folder
                  files = os.listdir(shared_files_path)
                  num_files = len(files)
        
                  # Send success message with file count
                  response = f"SharedFiles accessed successfully. {num_files} file(s) available:\n"
                  for file in files:
                      response += f"- {file}\n"
        
                  client_socket.send(response.encode('utf-8'))
              except Exception as e:
                  error_msg = f"Error accessing SharedFiles: {str(e)}"
                  client_socket.send(error_msg.encode('utf-8'))

            # Check for download file command (TCP)
            elif data.startswith("/download "):
                 parts = data.split(" ", 1)
                 if len(parts) == 2:
                      filename = parts[1]
                      filepath = os.path.join(shared_files_path, filename)
        
                 # Check if file exists
                 if os.path.exists(filepath):
                     try:
                          # Get file size
                          file_size = os.path.getsize(filepath)
                
                          # Send file size first
                          client_socket.send(f"FILESIZE:{file_size}".encode('utf-8'))
                
                          # Wait for acknowledgment
                          ack = client_socket.recv(1024).decode('utf-8')
                
                          # Send file content
                          with open(filepath, 'rb') as f:
                             file_data = f.read()
                             client_socket.send(file_data)
                
                     except Exception as e:
                       error_msg = f"Error downloading file: {str(e)}"
                       client_socket.send(error_msg.encode('utf-8'))
                 else:
                    error_msg = f"File '{filename}' not found"
                    client_socket.send(error_msg.encode('utf-8'))
   

            else:
                formatted_message = f"{username}: {data}"
                broadcast_message(formatted_message, exclude_username=username)
                # We'll handle commands here later
            


            
    except:
        pass  # Handle unexpected disconnect
    finally:
        # Client left (gracefully or unexpectedly)
        remove_client(username)
        client_socket.close()

    


def main():
    # Get port from command line
    if len(sys.argv) != 2:
        print("Usage: python server.py [port]")
        sys.exit(1)
    
    port = int(sys.argv[1])
    # Get SharedFiles folder location
    shared_files_path = os.environ.get('SERVER_SHARED_FILES', './SharedFiles')
    
    # Check if folder exists
    if not os.path.exists(shared_files_path):
        print(f"SharedFiles folder not found at {shared_files_path}")
        sys.exit(1)
    
    print(f"SharedFiles folder: {shared_files_path}")

    # Create server socket
    server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server_socket.bind(('', port))
    server_socket.listen(50)

    # Create UDP socket for file transfers
    udp_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    udp_port = port + 1  # Use next port for UDP
    udp_socket.bind(('', udp_port))

    # Create separate TCP socket for file transfers (NEW)
    tcp_file_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    tcp_file_port = port + 2  # Use port + 2 for TCP file transfers
    tcp_file_socket.bind(('', tcp_file_port))
    tcp_file_socket.listen(5)

    
    print(f"Server listening on TCP port {port}")
    print(f"UDP file transfer port {udp_port}")
    print(f"TCP file transfer port {tcp_file_port}")

    # Start UDP handler in separate thread
    udp_thread = threading.Thread(target=handle_udp_downloads, args=(udp_socket, shared_files_path))
    udp_thread.daemon = True
    udp_thread.start()

    # Start TCP file handler (NEW)
    tcp_file_thread = threading.Thread(target=handle_tcp_file_transfers, args=(tcp_file_socket, shared_files_path))
    tcp_file_thread.daemon = True
    tcp_file_thread.start()

    
    # Accept clients in a loop
    while True:
        client_socket, address = server_socket.accept()#This line waits for a client to connect, then creates a connection with them.
        #This line creates a new thread so the server can handle one client without blocking others.
        #target=handle_client → the function that will run in that thread
        thread = threading.Thread(target=handle_client, args=(client_socket, address,shared_files_path,udp_port))
        thread.start()


if __name__ == "__main__":
    main()