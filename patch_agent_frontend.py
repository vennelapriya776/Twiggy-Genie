from pathlib import Path

path = Path("frontend/src/App.tsx")
source = path.read_text(encoding="utf-8")

def replace_once(old, new, label):
    global source
    count = source.count(old)
    if count != 1:
        raise SystemExit(f"STOP: Expected exactly 1 occurrence of {label}, found {count}. No file written.")
    source = source.replace(old, new, 1)

replace_once(
    'import { authAPI, restaurantAPI, cartAPI, orderAPI, agentAPI, type AgentChatTurn, type AgentToolActivity, type Restaurant, type Dish, type Cart, type OrderPreview, type OrderResult, type HighValueApproval } from "./api";',
    'import { authAPI, restaurantAPI, cartAPI, orderAPI, agentAPI, type AgentChatTurn, type AgentToolActivity, type Restaurant, type Dish, type Cart, type OrderPreview, type OrderResult, type HighValueApproval } from "./api";',
    "API import"
)

replace_once(
    'const [chatInput, setChatInput] = useState("");',
    '''const [chatInput, setChatInput] = useState("");
  const [agentLoading, setAgentLoading] = useState(false);
  const [agentToolCalls, setAgentToolCalls] = useState<AgentToolActivity[]>([]);
  const [agentPendingConfirmationId, setAgentPendingConfirmationId] = useState<string | null>(null);''',
    "chat input state"
)

replace_once(
    '''  const sendMessage = () => {
    const text = chatInput.trim();
    if (!text) return;
    setMessages((previous) => [
      ...previous,
      { role: "user", text },
      { role: "assistant",
        text: "I'm ready to help! The natural-language ordering agent is the next integration step. For now, use Discover to search restaurants and add dishes to your cart." },
    ]);
    setChatInput("");
  };''',
    '''  const sendMessage = async () => {
    const text = chatInput.trim();
    if (!text || agentLoading) return;

    const history: AgentChatTurn[] = messages
      .slice(-12)
      .map((message) => ({
        role: message.role === "assistant" ? "model" : "user",
        content: message.text,
      }));

    setMessages((previous) => [...previous, { role: "user", text }]);
    setChatInput("");
    setAgentLoading(true);
    setAgentToolCalls([]);
    setAgentPendingConfirmationId(null);

    try {
      const result = await agentAPI.chat(text, history);

      setMessages((previous) => [
        ...previous,
        { role: "assistant", text: result.reply },
      ]);

      setAgentToolCalls(result.tool_calls ?? []);
      setAgentPendingConfirmationId(result.pending_confirmation_id ?? null);

      if ((result.tool_calls ?? []).some((tool) => tool.name === "add_to_cart")) {
        await refreshCart();
      }
    } catch (err) {
      setMessages((previous) => [
        ...previous,
        {
          role: "assistant",
          text: `I couldn't complete that request. ${handleError(err)}`,
        },
      ]);
    } finally {
      setAgentLoading(false);
    }
  };

  const confirmAgentOrder = async () => {
    if (!agentPendingConfirmationId || loading) return;

    setLoading(true);
    setError("");

    try {
      const result = await orderAPI.place(agentPendingConfirmationId);
      setOrder(result);
      setAgentPendingConfirmationId(null);
      setCart(null);
      setNotice("Your order has been placed successfully!");
      await refreshCart();
    } catch (err) {
      setError(handleError(err));
    } finally {
      setLoading(false);
    }
  };''',
    "chat handler"
)

replace_once(
    '''    setMessages([
      {
        role: "assistant",
        text: "Hello! I'm Twiggy. Ready to discover something delicious?",
      },
    ]);
  };''',
    '''    setMessages([
      {
        role: "assistant",
        text: "Hello! I'm Twiggy. Ready to discover something delicious?",
      },
    ]);
    setAgentToolCalls([]);
    setAgentPendingConfirmationId(null);
  };''',
    "logout chat reset"
)

replace_once(
    '''              </div>

              <div className="suggestion-row">''',
    '''              </div>

              {agentToolCalls.length > 0 && (
                <div className="agent-activity">
                  <span className="eyebrow">LIVE ASSISTANT ACTIVITY</span>
                  {agentToolCalls.map((tool, index) => (
                    <div className="agent-activity-item" key={`${tool.name}-${index}`}>
                      <CheckCircle2 size={15} />
                      <span>{tool.name.replaceAll("_", " ")}</span>
                      <span>{tool.status}</span>
                    </div>
                  ))}
                </div>
              )}

              {agentLoading && (
                <div className="agent-thinking">
                  <LoaderCircle size={16} className="spin" />
                  Twiggy is thinking and checking the menu...
                </div>
              )}

              {agentPendingConfirmationId && (
                <div className="agent-confirmation">
                  <p>Twiggy has prepared your order. Review the order details above before confirming.</p>
                  <button onClick={confirmAgentOrder} disabled={loading}>
                    {loading ? "Placing order..." : "Confirm order"}
                  </button>
                </div>
              )}

              <div className="suggestion-row">''',
    "chat activity and confirmation UI"
)

replace_once(
    '''                  onKeyDown={(e) => {
                    if (e.key === "Enter") sendMessage();
                  }}
                />
                <button onClick={sendMessage} disabled={!chatInput.trim()}>''',
    '''                  onKeyDown={(e) => {
                    if (e.key === "Enter" && !agentLoading) sendMessage();
                  }}
                  disabled={agentLoading}
                />
                <button onClick={sendMessage} disabled={!chatInput.trim() || agentLoading}>''',
    "chat input loading controls"
)

replace_once(
    '''              <p className="chat-disclaimer">
                AI ordering integration is being connected next. Orders placed through Discover use the live API.
              </p>''',
    '''              <p className="chat-disclaimer">
                Twiggy uses live restaurant and menu data. Orders are placed only after your explicit confirmation.
              </p>''',
    "chat disclaimer"
)

path.write_text(source, encoding="utf-8")
print("App.tsx updated successfully.")

