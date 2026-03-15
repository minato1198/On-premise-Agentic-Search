from agent import get_agent

def debug_tool_output():
    agent = get_agent()
    # 実際にあるドキュメントに関連しそうな質問を投げて、ツールが何を返しているか見る
    result = agent.invoke({"messages": [{"role": "user", "content": "内容について教えて"}]})
    
    for msg in result["messages"]:
        if msg.type == "tool":
            print("--- TOOL OUTPUT ---")
            print(msg.content)
            print("------------------")

if __name__ == "__main__":
    debug_tool_output()
