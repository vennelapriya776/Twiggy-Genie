
import { useEffect, useState } from "react";
import {
  ShoppingBag, Search, Send, Sparkles, ChefHat, Clock3, Star,
  Plus, Minus, Trash2, LogOut, UtensilsCrossed, MapPin,
  ArrowRight, X, CheckCircle2, LoaderCircle, MessageCircle,
} from "lucide-react";

import { authAPI, restaurantAPI, cartAPI, orderAPI, agentAPI, type AgentChatTurn, type AgentToolActivity, type Restaurant, type Dish, type Cart, type OrderPreview, type OrderResult, type HighValueApproval } from "./api";

import "./App.css";

type ChatMessage = {
  role: "assistant" | "user";
  text: string;
};

type DeliveryCoordinates = {
  latitude: number;
  longitude: number;
};

const HIGH_VALUE_THRESHOLD = 2000;

function App() {
  const [token, setToken] = useState(
    localStorage.getItem("twiggy_token") || ""
  );

  const [authMode, setAuthMode] = useState<"login" | "register">("login");
  const [authLoading, setAuthLoading] = useState(false);
  const [authError, setAuthError] = useState("");

  const [form, setForm] = useState({
    full_name: "",
    email: "",
    password: "",
    city: "Hyderabad",
    address: "",
    diet: "veg",
    default_budget: 500,
  });

  const [restaurants, setRestaurants] = useState<Restaurant[]>([]);
  const [selectedRestaurant, setSelectedRestaurant] =
    useState<Restaurant | null>(null);
  const [menu, setMenu] = useState<Dish[]>([]);
  const [cart, setCart] = useState<Cart | null>(null);

  const [loading, setLoading] = useState(false);
  const [menuLoading, setMenuLoading] = useState(false);
  const [search, setSearch] = useState("");
  const [activeTab, setActiveTab] = useState("discover");

  const [messages, setMessages] = useState<ChatMessage[]>([
    {
      role: "assistant",
      text: "Hello! I'm Twiggy, your food ordering companion. Explore restaurants or tell me what you're craving. I'll help you find something delicious!",
    },
  ]);

  const [chatInput, setChatInput] = useState("");
    const [agentLoading, setAgentLoading] = useState(false);
  const [agentToolCalls, setAgentToolCalls] = useState<AgentToolActivity[]>([]);
  const [agentPendingConfirmationId, setAgentPendingConfirmationId] = useState<string | null>(null);
const [deliveryAddress, setDeliveryAddress] = useState("");
  const [deliveryCoordinates, setDeliveryCoordinates] =
    useState<DeliveryCoordinates | null>(null);
  const [locationLoading, setLocationLoading] = useState(false);
  const [locationMessage, setLocationMessage] = useState("");

  const [preview, setPreview] = useState<OrderPreview | null>(null);
  const [order, setOrder] = useState<OrderResult | null>(null);

  const [requiresHighValueApproval, setRequiresHighValueApproval] =
    useState(false);
  const [highValueTotal, setHighValueTotal] = useState(0);
  const [, setHighValueApproval] =
    useState<HighValueApproval | null>(null);

  const [notice, setNotice] = useState("");
  const [error, setError] = useState("");
  const [showCart, setShowCart] = useState(false);

  const money = (value: number) =>
    `₹${value.toLocaleString("en-IN", {
      maximumFractionDigits: 2,
    })}`;

  const handleError = (err: unknown) => {
    if (typeof err === "object" && err !== null && "response" in err) {
      const response = (
        err as {
          response?: { data?: { detail?: string | object } };
        }
      ).response;

      const detail = response?.data?.detail;

      if (typeof detail === "string") return detail;
      if (detail && typeof detail === "object") {
        return JSON.stringify(detail);
      }
    }

    return "Something went wrong. Please try again.";
  };

  const resetCheckoutState = () => {
    setPreview(null);
    setRequiresHighValueApproval(false);
    setHighValueTotal(0);
    setHighValueApproval(null);
  };

  const useCurrentLocation = () => {
    setLocationMessage("");
    setError("");

    if (!navigator.geolocation) {
      setLocationMessage(
        "Location access is not supported by this browser."
      );
      return;
    }

    setLocationLoading(true);

    navigator.geolocation.getCurrentPosition(
      (position) => {
        setDeliveryCoordinates({
          latitude: position.coords.latitude,
          longitude: position.coords.longitude,
        });

        setLocationMessage(
          "Current location captured. Use this only if you're ordering to this location."
        );

        setLocationLoading(false);
      },
      (locationError) => {
        let message = "Unable to retrieve your location.";

        if (locationError.code === locationError.PERMISSION_DENIED) {
          message =
            "Location permission was denied. Allow location access in your browser settings.";
        } else if (
          locationError.code === locationError.POSITION_UNAVAILABLE
        ) {
          message = "Your current location is unavailable.";
        } else if (locationError.code === locationError.TIMEOUT) {
          message = "Location request timed out. Please try again.";
        }

        setLocationMessage(message);
        setLocationLoading(false);
      },
      {
        enableHighAccuracy: true,
        timeout: 15000,
        maximumAge: 60000,
      }
    );
  };

  const loadData = async () => {
    setLoading(true);
    setError("");

    try {
      const result = await restaurantAPI.search();
      setRestaurants(result.restaurants);

      try {
        const currentCart = await cartAPI.view();
        setCart(currentCart);
      } catch {
        setCart(null);
      }
    } catch (err) {
      setError(handleError(err));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (token) loadData();
  }, [token]);

  const authenticate = async () => {
    setAuthLoading(true);
    setAuthError("");

    try {
      if (authMode === "register") {
        await authAPI.register({
          ...form,
          allergens: [],
        });
      }

      const response = await authAPI.login(form.email, form.password);
      const newToken = response.data.access_token;

      localStorage.setItem("twiggy_token", newToken);
      setToken(newToken);
    } catch (err) {
      setAuthError(handleError(err));
    } finally {
      setAuthLoading(false);
    }
  };

  const logout = () => {
    localStorage.removeItem("twiggy_token");
    setToken("");
    setCart(null);
    setRestaurants([]);
    resetCheckoutState();
    setOrder(null);
    setDeliveryCoordinates(null);
    setLocationMessage("");
    setMessages([
      {
        role: "assistant",
        text: "Hello! I'm Twiggy. Ready to discover something delicious?",
      },
    ]);
      setAgentToolCalls([]);
    setAgentPendingConfirmationId(null);
};

  const openMenu = async (restaurant: Restaurant) => {
    setSelectedRestaurant(restaurant);
    setMenuLoading(true);
    setError("");

    try {
      const result = await restaurantAPI.menu(restaurant.id);
      setMenu(result.dishes);
    } catch (err) {
      setError(handleError(err));
    } finally {
      setMenuLoading(false);
    }
  };

  const refreshCart = async () => {
    try {
      const result = await cartAPI.view();
      setCart(result);
    } catch {
      setCart(null);
    }
  };

  const addDish = async (dish: Dish) => {
    if (!selectedRestaurant) return;

    setError("");

    try {
      await cartAPI.add(selectedRestaurant.id, dish.id, 1);
      resetCheckoutState();
      await refreshCart();
      setNotice(`${dish.name} added to your cart.`);
    } catch (err) {
      setError(handleError(err));
    }
  };

  const changeQuantity = async (dishId: string, quantity: number) => {
    if (!cart) return;

    try {
      if (quantity <= 0) {
        await cartAPI.remove(dishId);
      } else {
        await cartAPI.update(dishId, quantity);
      }

      resetCheckoutState();
      await refreshCart();
    } catch (err) {
      setError(handleError(err));
    }
  };

  const startCheckout = () => {
    setShowCart(false);
    resetCheckoutState();
    setError("");
    setActiveTab("discover");
  };

  const createPreview = async (approvalId?: string) => {
    if (!deliveryAddress.trim()) {
      setError("Please enter your delivery address.");
      return;
    }

    setLoading(true);
    setError("");

    try {
      const result = await orderAPI.preview(
        deliveryAddress,
        approvalId,
        deliveryCoordinates?.latitude,
        deliveryCoordinates?.longitude
      );

      setPreview(result);
      setRequiresHighValueApproval(false);
      setHighValueTotal(0);
      setHighValueApproval(null);
    } catch (err) {
      const response = (
        err as {
          response?: {
            status?: number;
            data?: {
              detail?: string | {
                requires_high_value_confirmation?: boolean;
                total_amount?: number;
                message?: string;
              };
            };
          };
        }
      )?.response;

      const detail = response?.data?.detail;

      const isHighValueRejection =
        response?.status === 409 &&
        (
          (typeof detail === "object" &&
            detail !== null &&
            detail.requires_high_value_confirmation === true) ||
          (typeof detail === "string" &&
            /high.?value|2000|approval/i.test(detail))
        );

      if (isHighValueRejection) {
        const amount =
          typeof detail === "object" && detail !== null
            ? Number(detail.total_amount ?? cart?.total_amount ?? 0)
            : cart?.total_amount ?? 0;

        setHighValueTotal(amount);
        setRequiresHighValueApproval(true);
        setPreview(null);
        setHighValueApproval(null);
        setError("");
      } else {
        setError(handleError(err));
      }
    } finally {
      setLoading(false);
    }
  };

  const approveHighValueOrder = async () => {
    setLoading(true);
    setError("");

    try {
      const approval = await orderAPI.approveHighValue();
      setHighValueApproval(approval);

      await createPreview(approval.approval_id);
    } catch (err) {
      setError(handleError(err));
    } finally {
      setLoading(false);
    }
  };

  const confirmOrder = async () => {
    if (!preview) return;

    setLoading(true);
    setError("");

    try {
      const result = await orderAPI.place(preview.confirmation_id);

      setOrder(result);
      resetCheckoutState();
      setCart(null);
      setNotice("Your order has been placed successfully!");
      await refreshCart();
    } catch (err) {
      setError(handleError(err));
      resetCheckoutState();
    } finally {
      setLoading(false);
    }
  };

  const sendMessage = async () => {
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

      if (
        (result.tool_calls ?? []).some(
          (tool) => tool.name === "add_to_cart" || tool.name === "clear_cart"
        )
      ) {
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
  };

  const filteredRestaurants = restaurants.filter((restaurant) => {
    const value = search.toLowerCase();

    return (
      restaurant.name.toLowerCase().includes(value) ||
      restaurant.cuisine.toLowerCase().includes(value)
    );
  });

  const cartCount =
    cart?.items.reduce((total, item) => total + item.quantity, 0) || 0;

  if (!token) {
    return (
      <div className="auth-page">
        <div className="auth-decoration decoration-one" />
        <div className="auth-decoration decoration-two" />

        <div className="auth-card">
          <div className="brand-logo">
            <div className="brand-icon"><ChefHat size={25} /></div>
            <span>twiggy<span className="brand-accent">.</span></span>
          </div>

          <div className="auth-heading">
            <span className="eyebrow">
              <Sparkles size={14} /> YOUR PERSONAL FOOD GENIE
            </span>
            <h1>{authMode === "login" ? "Welcome back." : "Let's get cooking."}</h1>
            <p>
              {authMode === "login"
                ? "Sign in to discover food you'll love."
                : "Create your account and personalize your food journey."}
            </p>
          </div>

          <div className="auth-form">
            {authMode === "register" && (
              <>
                <label>Full name</label>
                <input
                  placeholder="Your name"
                  value={form.full_name}
                  onChange={(e) => setForm({ ...form, full_name: e.target.value })}
                />
              </>
            )}

            <label>Email address</label>
            <input
              type="email"
              placeholder="you@example.com"
              value={form.email}
              onChange={(e) => setForm({ ...form, email: e.target.value })}
            />

            <label>Password</label>
            <input
              type="password"
              placeholder="At least 8 characters"
              value={form.password}
              onChange={(e) => setForm({ ...form, password: e.target.value })}
            />

            {authMode === "register" && (
              <>
                <label>City</label>
                <input
                  value={form.city}
                  onChange={(e) => setForm({ ...form, city: e.target.value })}
                />

                <label>Delivery address</label>
                <input
                  value={form.address}
                  onChange={(e) => setForm({ ...form, address: e.target.value })}
                  placeholder="Your delivery address"
                />

                <label>Food preference</label>
                <select
                  value={form.diet}
                  onChange={(e) => setForm({ ...form, diet: e.target.value })}
                >
                  <option value="veg">Vegetarian</option>
                  <option value="nonveg">Non-vegetarian</option>
                  <option value="eggetarian">Eggetarian</option>
                  <option value="jain">Jain</option>
                </select>
              </>
            )}

            {authError && <div className="error-message">{authError}</div>}

            <button
              className="primary-button full-button"
              onClick={authenticate}
              disabled={authLoading}
            >
              {authLoading ? (
                <LoaderCircle className="spin" size={18} />
              ) : (
                <>
                  {authMode === "login" ? "Sign in" : "Create account"}
                  <ArrowRight size={18} />
                </>
              )}
            </button>
          </div>

          <p className="auth-switch">
            {authMode === "login" ? "New to Twiggy? " : "Already have an account? "}
            <button
              onClick={() => {
                setAuthMode(authMode === "login" ? "register" : "login");
                setAuthError("");
              }}
            >
              {authMode === "login" ? "Create an account" : "Sign in"}
            </button>
          </p>

          <div className="auth-footer">
            <span>Discover.</span><span>Choose.</span><span>Enjoy.</span>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand-logo sidebar-brand">
          <div className="brand-icon"><ChefHat size={22} /></div>
          <span>twiggy<span className="brand-accent">.</span></span>
        </div>

        <button
          className="new-chat-button"
          onClick={() => {
            setMessages([{
              role: "assistant",
              text: "Hey! What are you craving today?",
            }]);
                        setAgentToolCalls([]);
            setAgentPendingConfirmationId(null);
setActiveTab("chat");
          }}
        >
          <Plus size={18} /> New conversation
        </button>

        <div className="sidebar-label">WORKSPACE</div>

        <button
          className={`nav-link ${activeTab === "discover" ? "active" : ""}`}
          onClick={() => setActiveTab("discover")}
        >
          <Search size={18} /> Discover food
        </button>

        <button
          className={`nav-link ${activeTab === "chat" ? "active" : ""}`}
          onClick={() => setActiveTab("chat")}
        >
          <MessageCircle size={18} /> AI assistant
        </button>

        <button className="nav-link" onClick={() => setShowCart(true)}>
          <ShoppingBag size={18} /> Your cart
          {cartCount > 0 && <span className="nav-count">{cartCount}</span>}
        </button>

        <div className="sidebar-spacer" />

        <div className="sidebar-promo">
          <div className="promo-icon"><Sparkles size={18} /></div>
          <strong>A little more joy.</strong>
          <p>Great food, thoughtful choices, effortless ordering.</p>
        </div>

        <div className="profile-button">
          <div className="avatar">T</div>
          <div className="profile-info">
            <strong>Twiggy member</strong>
            <span>Food explorer</span>
          </div>
          <button className="logout-button" onClick={logout}>
            <LogOut size={17} />
          </button>
        </div>
      </aside>

      <main className="main-area">
        <header className="topbar">
          <div className="breadcrumb">
            <span>Workspace</span><span>/</span>
            <strong>{activeTab === "discover" ? "Discover" : "AI Assistant"}</strong>
          </div>

          <div className="topbar-actions">
            <span className="online-indicator"><span /> API connected</span>
            <button className="cart-top-button" onClick={() => setShowCart(true)}>
              <ShoppingBag size={18} /><span>Cart</span>
              {cartCount > 0 && <b>{cartCount}</b>}
            </button>
          </div>
        </header>

        <div className="content-area">
          {error && (
            <div className="error-banner">
              <span>{error}</span>
              <button onClick={() => setError("")}><X size={16} /></button>
            </div>
          )}

          {notice && (
            <div className="success-banner">
              <CheckCircle2 size={17} /> {notice}
              <button onClick={() => setNotice("")}><X size={16} /></button>
            </div>
          )}

          {activeTab === "discover" && (
            <>
              <section className="welcome-section">
                <div>
                  <span className="eyebrow">
                    <Sparkles size={14} /> YOUR NEXT FAVOURITE MEAL
                  </span>
                  <h1>Good food starts<br />with a little <span>magic.</span></h1>
                  <p>Explore handpicked restaurants and find something worth craving.</p>
                </div>
                <div className="welcome-art">
                  <div className="art-circle"><UtensilsCrossed size={62} /></div>
                  <span className="art-sparkle sparkle-a">✳</span>
                  <span className="art-sparkle sparkle-b">✦</span>
                </div>
              </section>

              <section className="search-section">
                <Search size={20} />
                <input
                  placeholder="Search restaurants or cuisines..."
                  value={search}
                  onChange={(e) => setSearch(e.target.value)}
                />
                <span className="search-shortcut">SEARCH</span>
              </section>

              <div className="section-heading">
                <div>
                  <span className="eyebrow">CURATED FOR YOU</span>
                  <h2>Explore restaurants</h2>
                  <p>Discover places serving up something special.</p>
                </div>
                <span className="result-count">{filteredRestaurants.length} places</span>
              </div>

              {loading ? (
                <div className="loading-state">
                  <LoaderCircle className="spin" size={30} />
                  <p>Finding delicious places...</p>
                </div>
              ) : (
                <div className="restaurant-grid">
                  {filteredRestaurants.map((restaurant, index) => (
                    <article className="restaurant-card" key={restaurant.id}>
                      <div className={`restaurant-art art-${index % 6}`}>
                        <div className="restaurant-art-icon">
                          {index % 3 === 0 ? "🍲" : index % 3 === 1 ? "🥘" : "🍛"}
                        </div>
                        <span className="art-tag">{restaurant.cuisine}</span>
                        <span className="art-id">{restaurant.id}</span>
                      </div>

                      <div className="restaurant-details">
                        <div className="restaurant-title-row">
                          <h3>{restaurant.name}</h3>
                          <span className="rating">
                            <Star size={13} fill="currentColor" />
                            {restaurant.rating.toFixed(1)}
                          </span>
                        </div>

                        <p className="restaurant-subtitle">
                          {restaurant.cuisine} · {restaurant.city}
                        </p>

                        <div className="restaurant-meta">
                          <span>
                            <Clock3 size={14} />
                            {restaurant.estimated_delivery_minutes ?? "ETA unavailable"}
                            {restaurant.estimated_delivery_minutes !== null ? " min" : ""}
                          </span>
                          <span>{restaurant.matching_dishes_count} dishes</span>
                        </div>

                        <button
                          className="restaurant-action"
                          onClick={() => openMenu(restaurant)}
                        >
                          Explore menu <ArrowRight size={16} />
                        </button>
                      </div>
                    </article>
                  ))}
                </div>
              )}

              {!loading && filteredRestaurants.length === 0 && (
                <div className="empty-state">
                  <Search size={30} />
                  <h3>No restaurants found</h3>
                  <p>Try searching for another restaurant or cuisine.</p>
                </div>
              )}
            </>
          )}

          {activeTab === "chat" && (
            <section className="chat-page">
              <div className="chat-heading">
                <div className="chat-avatar"><Sparkles size={24} /></div>
                <div>
                  <span className="eyebrow">YOUR FOOD COMPANION</span>
                  <h1>Let's find your next meal.</h1>
                  <p>Talk food, discover flavours and build your perfect order.</p>
                </div>
              </div>

              <div className="chat-messages">
                {messages.map((message, index) => (
                  <div className={`message-row ${message.role}`} key={index}>
                    {message.role === "assistant" && (
                      <div className="message-avatar"><Sparkles size={17} /></div>
                    )}
                    <div className="message-bubble">{message.text}</div>
                  </div>
                ))}
              </div>

              
              {agentToolCalls.length > 0 && (
                <div className="agent-activity">
                  <span className="eyebrow">LIVE ASSISTANT ACTIVITY</span>
                  {agentToolCalls.map((tool, index) => (
                    <div className="agent-activity-item" key={`${tool.name}-${index}`}>
                      <CheckCircle2 size={15} />
                      <span>{tool.name.replace(/_/g, " ")}</span>
                      <span>{tool.status}</span>
                    </div>
                  ))}
                </div>
              )}

              {agentLoading && (
                <div className="agent-thinking">
                  <LoaderCircle size={16} />
                  Twiggy is thinking and checking the menu...
                </div>
              )}

              {agentPendingConfirmationId && (
                <div className="agent-confirmation">
                  <p>
                    Twiggy has prepared your order. Review the order details above
                    before confirming.
                  </p>
                  <button onClick={confirmAgentOrder} disabled={loading}>
                    {loading ? "Placing order..." : "Confirm order"}
                  </button>
                </div>
              )}

              <div className="suggestion-row">
                {[
                  "Find something vegetarian",
                  "Show popular restaurants",
                  "Help me choose dinner",
                ].map((suggestion) => (
                  <button key={suggestion} onClick={() => setChatInput(suggestion)}>
                    {suggestion}
                  </button>
                ))}
              </div>

              <div className="chat-input-container">
                <input
                  placeholder="Tell Twiggy what you're craving..."
                  value={chatInput}
                  onChange={(e) => setChatInput(e.target.value)}
                  onKeyDown={(e) => {
                    if (e.key === "Enter" && !agentLoading) sendMessage();
                  }}
                  disabled={agentLoading}
                />
                <button onClick={sendMessage} disabled={!chatInput.trim() || agentLoading}>
                  <Send size={19} />
                </button>
              </div>
              <p className="chat-disclaimer">
                Twiggy uses live restaurant and menu data. Orders are placed only
                after your explicit confirmation.
              </p>
            </section>
          )}
        </div>
      </main>

      {selectedRestaurant && (
        <div className="modal-overlay" onClick={() => setSelectedRestaurant(null)}>
          <div className="menu-modal" onClick={(e) => e.stopPropagation()}>
            <div className="modal-header">
              <div>
                <span className="eyebrow">RESTAURANT MENU</span>
                <h2>{selectedRestaurant.name}</h2>
                <p>{selectedRestaurant.cuisine} · {selectedRestaurant.city}</p>
              </div>
              <button className="icon-button" onClick={() => setSelectedRestaurant(null)}>
                <X size={21} />
              </button>
            </div>

            <div className="menu-content">
              {menuLoading ? (
                <div className="loading-state">
                  <LoaderCircle className="spin" size={28} />
                  Loading menu...
                </div>
              ) : menu.map((dish) => (
                <div className="dish-row" key={dish.id}>
                  <div className="dish-visual">
                    <span className={dish.veg_type === "nonveg" ? "nonveg-dot" : "veg-dot"} />
                    <UtensilsCrossed size={19} />
                  </div>
                  <div className="dish-info">
                    <h3>{dish.name}</h3>
                    <p>{dish.veg_type} · Spice {dish.spice_level}/5 · {dish.prep_minutes} min</p>
                    <strong>{money(dish.price)}</strong>
                  </div>
                  <button className="add-button" onClick={() => addDish(dish)}>
                    <Plus size={17} /> Add
                  </button>
                </div>
              ))}

              {!menuLoading && menu.length === 0 && (
                <div className="empty-state">No eligible dishes available.</div>
              )}
            </div>

            <div className="modal-footer">
              <span>{menu.length} eligible dishes</span>
              <button className="primary-button" onClick={() => setShowCart(true)}>
                View cart <ShoppingBag size={17} />
              </button>
            </div>
          </div>
        </div>
      )}

      {showCart && (
        <div className="drawer-overlay" onClick={() => setShowCart(false)}>
          <aside className="cart-drawer" onClick={(e) => e.stopPropagation()}>
            <div className="drawer-header">
              <div>
                <span className="eyebrow">YOUR SELECTION</span>
                <h2>Your cart <span>({cartCount})</span></h2>
              </div>
              <button className="icon-button" onClick={() => setShowCart(false)}>
                <X size={22} />
              </button>
            </div>

            <div className="cart-content">
              {!cart || cart.items.length === 0 ? (
                <div className="empty-state">
                  <ShoppingBag size={36} />
                  <h3>Your cart is waiting.</h3>
                  <p>Add a few favourites to get started.</p>
                  <button className="primary-button" onClick={() => setShowCart(false)}>
                    Explore restaurants
                  </button>
                </div>
              ) : (
                <>
                  <div className="cart-restaurant">
                    <ChefHat size={17} /> {cart.restaurant_name}
                  </div>

                  {cart.items.map((item) => (
                    <div className="cart-item" key={item.dish_id}>
                      <div className="cart-item-details">
                        <strong>{item.dish_name}</strong>
                        <span>{money(item.unit_price)} each</span>
                      </div>

                      <div className="quantity-control">
                        <button onClick={() => changeQuantity(item.dish_id, item.quantity - 1)}>
                          <Minus size={13} />
                        </button>
                        <span>{item.quantity}</span>
                        <button onClick={() => changeQuantity(item.dish_id, item.quantity + 1)}>
                          <Plus size={13} />
                        </button>
                      </div>

                      <strong className="item-subtotal">{money(item.subtotal)}</strong>
                      <button className="remove-button" onClick={() => changeQuantity(item.dish_id, 0)}>
                        <Trash2 size={15} />
                      </button>
                    </div>
                  ))}
                </>
              )}
            </div>

            {cart && cart.items.length > 0 && (
              <div className="cart-checkout">
                <div className="total-line">
                  <span>Subtotal</span>
                  <strong>{money(cart.total_amount)}</strong>
                </div>
                <p>Final charges, if applicable, are subject to checkout.</p>
                <button className="primary-button full-button" onClick={startCheckout}>
                  Continue to checkout <ArrowRight size={17} />
                </button>
              </div>
            )}
          </aside>
        </div>
      )}

      {activeTab === "discover" && !showCart && !selectedRestaurant && (
        <div className="checkout-fab">
          <button onClick={() => setShowCart(true)}>
            <ShoppingBag size={18} /><span>Cart</span><b>{cartCount}</b>
          </button>
        </div>
      )}

      {activeTab === "discover" && !showCart && !selectedRestaurant && cart && (
        <div className="checkout-inline">
          <div>
            <strong>{cartCount} items in your cart</strong>
            <span>{money(cart.total_amount)} · {cart.restaurant_name}</span>
          </div>
          <button className="primary-button" onClick={startCheckout}>
            Checkout <ArrowRight size={16} />
          </button>
        </div>
      )}

      {requiresHighValueApproval && !preview && (
        <div className="modal-overlay">
          <div className="confirmation-modal">
            <div className="confirmation-icon">
              <ShoppingBag size={27} />
            </div>
            <span className="eyebrow">ADDITIONAL PURCHASE APPROVAL</span>
            <h2>This is a high-value order.</h2>
            <p className="confirmation-subtitle">
              Your order total is above ₹{HIGH_VALUE_THRESHOLD.toLocaleString("en-IN")}.
              Please review the amount and explicitly approve this purchase before continuing.
            </p>

            <div className="preview-total">
              <span>Current order total</span>
              <strong>{money(highValueTotal)}</strong>
            </div>

            <p className="confirmation-warning">
              This approval does not place your order. You will still review the order and confirm placement separately.
            </p>

            <button
              className="primary-button full-button"
              onClick={approveHighValueOrder}
              disabled={loading}
            >
              {loading ? (
                <>
                  <LoaderCircle className="spin" size={18} />
                  Processing approval...
                </>
              ) : (
                <>
                  I approve this high-value purchase
                  <ArrowRight size={17} />
                </>
              )}
            </button>

            <button
              className="text-button"
              onClick={() => {
                resetCheckoutState();
                setError("");
              }}
              disabled={loading}
            >
              Cancel and go back
            </button>
          </div>
        </div>
      )}

      {preview && (
        <div className="modal-overlay">
          <div className="confirmation-modal">
            <div className="confirmation-icon"><ShoppingBag size={27} /></div>
            <span className="eyebrow">FINAL ORDER REVIEW</span>
            <h2>Ready for something delicious?</h2>
            <p className="confirmation-subtitle">
              Review your order before placing it.
            </p>

            <div className="preview-items">
              {preview.items.map((item) => (
                <div key={item.dish_id}>
                  <span>{item.dish_name} × {item.quantity}</span>
                  <strong>{money(item.subtotal)}</strong>
                </div>
              ))}
            </div>

            <div className="preview-address">
              <MapPin size={17} />
              <span>{preview.delivery_address}</span>
            </div>

            {preview.estimated_delivery_minutes !== null && (
              <div className="preview-address">
                <Clock3 size={17} />
                <span>
                  Estimated delivery: {preview.estimated_delivery_minutes} minutes
                </span>
              </div>
            )}

            <div className="preview-total">
              <span>Order total</span>
              <strong>{money(preview.total_amount)}</strong>
            </div>

            {preview.total_amount > HIGH_VALUE_THRESHOLD && (
              <p className="confirmation-warning">
                <CheckCircle2 size={15} />
                High-value purchase approval recorded. Your final confirmation is still required below.
              </p>
            )}

            <p className="confirmation-warning">
              By selecting Place order, you authorize this purchase.
            </p>

            <button
              className="primary-button full-button"
              onClick={confirmOrder}
              disabled={loading}
            >
              {loading ? "Placing order..." : "Confirm and place order"}
              <ArrowRight size={17} />
            </button>

            <button
              className="text-button"
              onClick={() => {
                resetCheckoutState();
                setError("");
              }}
              disabled={loading}
            >
              Go back
            </button>
          </div>
        </div>
      )}

      {!preview && !requiresHighValueApproval && !order &&
        !showCart && activeTab === "discover" && cart && cart.items.length > 0 && (
          <div className="delivery-address-bar">
            <label>Delivery address</label>
            <input
              placeholder="Enter your delivery address"
              value={deliveryAddress}
              onChange={(e) => {
                setDeliveryAddress(e.target.value);
                setDeliveryCoordinates(null);
                setLocationMessage("");
              }}
            />

            <button
              type="button"
              className="primary-button"
              onClick={useCurrentLocation}
              disabled={locationLoading}
            >
              {locationLoading ? (
                <>
                  <LoaderCircle className="spin" size={17} />
                  Locating...
                </>
              ) : (
                <>
                  <MapPin size={17} />
                  Use my current location
                </>
              )}
            </button>

            {locationMessage && (
              <p className="location-message">{locationMessage}</p>
            )}

            {deliveryCoordinates && (
              <p className="location-message">
                <CheckCircle2 size={15} />
                Location coordinates captured for delivery ETA.
              </p>
            )}

            <button
              className="primary-button"
              onClick={() => createPreview()}
              disabled={loading}
            >
              {loading ? "Reviewing..." : "Review order"}
              <ArrowRight size={16} />
            </button>
          </div>
        )}

      {order && (
        <div className="modal-overlay">
          <div className="confirmation-modal success-modal">
            <div className="confirmation-icon success-icon">
              <CheckCircle2 size={32} />
            </div>
            <span className="eyebrow">ORDER CONFIRMED</span>
            <h2>Your food journey has begun!</h2>
            <p className="confirmation-subtitle">
              Your order was successfully placed.
            </p>

            <div className="order-reference">
              <span>ORDER NUMBER</span>
              <strong>#{order.order_id}</strong>
            </div>

            <div className="preview-total">
              <span>Amount paid / due</span>
              <strong>{money(order.total_amount)}</strong>
            </div>

            <button
              className="primary-button full-button"
              onClick={() => {
                setOrder(null);
                setActiveTab("discover");
              }}
            >
              Continue exploring <ArrowRight size={17} />
            </button>
          </div>
        </div>
      )}
    </div>
  );
}

export default App;
