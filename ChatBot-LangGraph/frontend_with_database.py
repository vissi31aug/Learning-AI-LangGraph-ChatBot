import streamlit as st
from backend_with_database import chatbot, retrieve_all_thread
from langchain_core.messages import BaseMessage, HumanMessage, AIMessageChunk
import uuid
import os

os.environ['LANGSMITH_PROJECT']='ChatBot-Project'

#thread_id=1


##### Utility Function for creating new thread #####
def generate_thread_id():
    thread_id=uuid.uuid4()
    return thread_id

def reset_chat():
    thread_id = generate_thread_id()
    st.session_state["thread_id"] = thread_id
    add_chat_thread(thread_id)  # ONLY place add_chat_thread is called
    st.session_state["message_history"] = []


def add_chat_thread(thread_id):
    if thread_id not in st.session_state['chat_thread']:
        st.session_state['chat_thread'].append(thread_id)

def load_chats(thread_id):
    state = chatbot.get_state({"configurable": {"thread_id": thread_id}})
    return state.values.get("messages", [])

###################################################

if 'message_history' not in st.session_state:
     st.session_state['message_history']=[]

if 'thread_id' not in st.session_state:
    st.session_state['thread_id']=generate_thread_id()

if 'chat_thread' not in st.session_state:
    st.session_state['chat_thread']= retrieve_all_thread()
#add_chat_thread(st.session_state['thread_id'])

if "thread_titles" not in st.session_state:
    st.session_state["thread_titles"] = {}

################## Sidebar UI ######################

st.sidebar.title('ChatBot')

if st.sidebar.button('New Chat'):
    reset_chat()

st.sidebar.header('Recents')

for thread_id in st.session_state["chat_thread"][::-1]:
    label = st.session_state["thread_titles"].get(thread_id, "New Chat")
    if st.sidebar.button(label,key=thread_id):
        st.session_state["thread_id"]=thread_id
        messages = load_chats(thread_id)
        temp_msg = []
        for msg in messages:
            if isinstance(msg,HumanMessage):
                role = "user"
            else:
                role = "assistant"
            temp_msg.append({"role": role, "content": msg.text})

        st.session_state["message_history"] = temp_msg
        st.rerun()



####################################################





for message in st.session_state['message_history']:
     with st.chat_message(message['role']):
          st.text(message['content'])



CONFIG = {
          "configurable": {"thread_id": st.session_state['thread_id']},
          "metadata":{
              "thread_id":st.session_state["thread_id"]
          },
          "run_name":"chat_run"
          }

def stream_response(user_input: str):
    for message_chunk, metadata in chatbot.stream(
        {"messages": [HumanMessage(content=user_input)]},
        config=CONFIG,
        stream_mode="messages",
    ):
        # Only stream assistant chunks (ignores ToolMessage / HumanMessage replays)
        if not isinstance(message_chunk, AIMessageChunk):
            continue

        # .text automatically extracts plain text from both str and list-of-dicts blocks
        text = message_chunk.text
        if text:
            yield text

user_input= st.chat_input('Type here..')
# Only add this thread to Recents once the user sends a message
#add_chat_thread(st.session_state["thread_id"])

if user_input:
    current_id = st.session_state["thread_id"]
    add_chat_thread(current_id)
    # Set the sidebar label using the first message sent in this thread
    if current_id not in st.session_state["thread_titles"]:
        short_title = user_input[:30] + ("..." if len(user_input) > 30 else "")
        st.session_state["thread_titles"][current_id] = short_title
    # Only add this thread to Recents once the user sends a message
    #add_chat_thread(st.session_state["thread_id"])

    st.session_state['message_history'].append({'role':'user', 'content':user_input})
    with st.chat_message('user'):
        #st.text(user_input)
        st.markdown(user_input)
    
      
    with st.chat_message("assistant"):
       ai_msg = st.write_stream(stream_response(user_input))

    st.session_state["message_history"].append({"role": "assistant", "content": ai_msg})

    st.rerun()

   
