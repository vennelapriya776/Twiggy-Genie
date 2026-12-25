
import axios from "axios";

const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL || "https://twiggy-genie-api-yxzd.onrender.com",
  headers: { "Content-Type": "application/json" },
});

api.interceptors.request.use((config) => {
  const token = localStorage.getItem("twiggy_token");
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

export interface UserProfile {
  id: number;
  email: string;
  full_name: string;
  city: string;
  address: string | null;
  diet: string;
  allergens: string[];
  default_budget: number;
}

export interface Restaurant {
  id: string;
  name: string;
  city: string;
  cuisine: string;
  rating: number;
  price_band: number;
  is_open: boolean;
  estimated_delivery_minutes: number | null;
  matching_dishes_count: number;
}

export interface Dish {
  id: string;
  restaurant_id: string;
  name: string;
  veg_type: string;
  jain_friendly: boolean;
  spice_level: number;
  allergens: string[];
  price: number;
  prep_minutes: number;
  rating: number;
}

export interface CartItem {
  dish_id: string;
  dish_name: string;
  quantity: number;
  unit_price: number;
  subtotal: number;
}

export interface Cart {
  cart_id: number;
  restaurant_id: string;
  restaurant_name: string;
  status: string;
  items: CartItem[];
  total_amount: number;
}

export interface OrderPreview {
  confirmation_id: string;
  cart_id: number;
  restaurant_id: string;
  restaurant_name: string;
  items: CartItem[];
  total_amount: number;
  estimated_delivery_minutes: number | null;
  delivery_address: string;
  expires_in_seconds: number;
}

export interface HighValueApproval {
  approval_id: string;
  cart_id: number;
  total_amount: number;
  expires_in_seconds: number;
}

export interface OrderResult {
  order_id: number;
  restaurant_id: string;
  status: string;
  total_amount: number;
  delivery_address: string;
  estimated_delivery_minutes: number | null;
}

export interface DeliveryLocation {
  latitude: number;
  longitude: number;
}

export interface AgentChatTurn {
  role: "user" | "model";
  content: string;
}

export interface AgentToolActivity {
  name: string;
  arguments: Record<string, unknown>;
  status: string;
}

export interface AgentChatResponse {
  reply: string;
  tool_calls: AgentToolActivity[];
  pending_confirmation_id: string | null;
}

export const authAPI = {
  login: (email: string, password: string) =>
    api.post("/api/auth/login", { email, password }),

  register: (data: {
    email: string;
    full_name: string;
    password: string;
    city: string;
    address: string;
    diet: string;
    allergens: string[];
    default_budget: number;
  }) => api.post("/api/auth/register", data),
};

export const restaurantAPI = {
  search: async () => {
    const response = await api.get("/api/restaurants/search");
    return response.data as {
      total: number;
      restaurants: Restaurant[];
    };
  },

  menu: async (restaurantId: string) => {
    const response = await api.get(
      `/api/restaurants/${restaurantId}/menu`
    );
    return response.data as {
      restaurant_id: string;
      restaurant_name: string;
      total_dishes: number;
      dishes: Dish[];
    };
  },
};

export const cartAPI = {
  view: async () => {
    const response = await api.get("/api/cart");
    return response.data as Cart;
  },

  add: (restaurant_id: string, dish_id: string, quantity = 1) =>
    api.post("/api/cart/items", {
      restaurant_id,
      dish_id,
      quantity,
    }),

  update: (dishId: string, quantity: number) =>
    api.patch(`/api/cart/items/${dishId}`, { quantity }),

  remove: (dishId: string) =>
    api.delete(`/api/cart/items/${dishId}`),
};

export const orderAPI = {
  approveHighValue: async () => {
    const response = await api.post(
      "/api/orders/high-value-approval"
    );
    return response.data as HighValueApproval;
  },

  preview: async (
    delivery_address: string,
    high_value_approval_id?: string,
    delivery_latitude?: number,
    delivery_longitude?: number
  ) => {
    const response = await api.post("/api/orders/preview", {
      delivery_address,
      ...(high_value_approval_id
        ? { high_value_approval_id }
        : {}),
      ...(delivery_latitude !== undefined
        ? { delivery_latitude }
        : {}),
      ...(delivery_longitude !== undefined
        ? { delivery_longitude }
        : {}),
    });

    return response.data as OrderPreview;
  },

  place: async (confirmation_id: string) => {
    const response = await api.post("/api/orders/place", {
      confirmation_id,
    });
    return response.data as OrderResult;
  },

  track: async (orderId: number) => {
    const response = await api.get(`/api/orders/${orderId}/track`);
    return response.data;
  },
};

export const agentAPI = {
  chat: async (
    message: string,
    history: AgentChatTurn[] = []
  ) => {
    const response = await api.post("/api/agent/chat", {
      message,
      history,
    });

    return response.data as AgentChatResponse;
  },
};

export default api;

