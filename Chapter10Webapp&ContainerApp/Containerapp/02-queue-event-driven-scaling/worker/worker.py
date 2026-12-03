import os,time,socket
from azure.storage.queue import QueueClient
from azure.core.exceptions import AzureError
q=QueueClient.from_connection_string(os.environ["AZURE_STORAGE_CONNECTION_STRING"],os.getenv("QUEUE_NAME","work-items"))
q.create_queue()
delay=int(os.getenv("PROCESS_SECONDS","8"))
print("Worker online: "+socket.gethostname(),flush=True)
while True:
    try:
        found=False
        for m in q.receive_messages(messages_per_page=1,visibility_timeout=60):
            found=True
            print("START "+m.id+" "+m.content,flush=True)
            time.sleep(delay)
            q.delete_message(m)
            print("DONE "+m.id,flush=True)
        if not found: time.sleep(3)
    except AzureError as e:
        print("Storage error: "+str(e),flush=True); time.sleep(5)
    except Exception as e:
        print("Worker error: "+str(e),flush=True); time.sleep(5)
