"use client";

import * as React from "react";
import {
  Bot,
  Lightbulb,
  Loader2,
  Send,
  ShieldCheck,
  User,
} from "lucide-react";
import { askAssistant } from "@/lib/api";
import { createClient } from "@/lib/supabase/client";
import type { AssistantChatTurn } from "@/types/database";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Input } from "@/components/ui/input";

interface ChatMessage {
  id: string;
  role: "user" | "assistant";
  content: string;
  toolsUsed?: string[];
  insights?: string[];
}

const SUGGESTED_QUESTIONS = [
  "How much did I sell today?",
  "What are my total expenses this month?",
  "What is my operating result?",
  "What is my biggest expense category?",
  "Show my recent transactions.",
  "How much did I spend on stock purchases?",
];

export function AssistantClient({
  businessId,
  businessName,
  currency,
}: {
  businessId: string;
  businessName: string;
  currency: string;
}) {
  const [messages, setMessages] = React.useState<ChatMessage[]>([
    {
      id: "welcome",
      role: "assistant",
      content: `Hello! Ask me anything about ${businessName}'s confirmed ${currency} sales, expenses, categories, or operating result. All figures come strictly from your verified database calculations.`,
    },
  ]);
  const [input, setInput] = React.useState("");
  const [loading, setLoading] = React.useState(false);
  const [error, setError] = React.useState<string | null>(null);
  const nextIdRef = React.useRef(1);

  async function sendMessage(question: string) {
    const trimmed = question.trim();
    if (!trimmed || loading) return;

    setError(null);
    const userId = `user-${nextIdRef.current++}`;
    const assistantId = `assistant-${nextIdRef.current++}`;

    const priorTurns: AssistantChatTurn[] = messages
      .filter((m) => m.id !== "welcome")
      .slice(-8)
      .map((m) => ({ role: m.role, content: m.content }));

    const userMsg: ChatMessage = {
      id: userId,
      role: "user",
      content: trimmed,
    };
    setMessages((prev) => [...prev, userMsg]);
    setInput("");
    setLoading(true);

    try {
      const supabase = createClient();
      const {
        data: { session },
      } = await supabase.auth.getSession();

      if (!session?.access_token) {
        throw new Error("Your session expired. Please sign in again.");
      }

      const res = await askAssistant(
        businessId,
        session.access_token,
        trimmed,
        priorTurns
      );

      const reply: ChatMessage = {
        id: assistantId,
        role: "assistant",
        content: res.answer,
        toolsUsed: res.tools_used.map((t) => t.tool_name),
        insights: res.insights,
      };
      setMessages((prev) => [...prev, reply]);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Unable to get a response from BizMate AI Assistant."
      );
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="space-y-6">
      <Alert variant="default" className="flex items-center gap-2.5">
        <ShieldCheck className="h-4 w-4 shrink-0 text-emerald-600" />
        <span>
          BizMate AI Assistant uses only 5 approved backend calculation tools and never runs
          arbitrary SQL or modifies your financial records.
        </span>
      </Alert>

      {error ? <Alert variant="destructive">{error}</Alert> : null}

      <Card>
        <CardHeader>
          <CardTitle>Business Brain Chat</CardTitle>
          <CardDescription>
            Click a suggested question or type your own question about {businessName}.
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="flex flex-wrap gap-2">
            {SUGGESTED_QUESTIONS.map((q) => (
              <button
                key={q}
                type="button"
                disabled={loading}
                onClick={() => void sendMessage(q)}
                className="rounded-full border border-neutral-200 bg-neutral-50 px-3 py-1.5 text-xs font-medium text-neutral-700 hover:border-emerald-300 hover:bg-emerald-50 hover:text-emerald-800 disabled:opacity-50 cursor-pointer"
              >
                {q}
              </button>
            ))}
          </div>

          <div className="space-y-4 rounded-xl border border-neutral-200 bg-neutral-50 p-4 max-h-[28rem] overflow-y-auto">
            {messages.map((msg) => (
              <div
                key={msg.id}
                className={`flex items-start gap-3 ${
                  msg.role === "user" ? "justify-end" : "justify-start"
                }`}
              >
                {msg.role === "assistant" ? (
                  <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-emerald-100 text-emerald-700">
                    <Bot className="h-4 w-4" />
                  </span>
                ) : null}

                <div className="space-y-2 max-w-xl">
                  <div
                    className={`rounded-xl px-3.5 py-2.5 text-sm whitespace-pre-line ${
                      msg.role === "user"
                        ? "bg-emerald-600 text-white"
                        : "border border-neutral-200 bg-white text-neutral-800"
                    }`}
                  >
                    {msg.content}
                  </div>

                  {process.env.NODE_ENV !== "production" &&
                  msg.toolsUsed &&
                  msg.toolsUsed.length > 0 ? (
                    <div className="flex flex-wrap items-center gap-1.5">
                      <span className="text-[11px] text-neutral-500">
                        Verified tools:
                      </span>
                      {msg.toolsUsed.map((tool, i) => (
                        <Badge
                          key={`${tool}-${i}`}
                          variant="neutral"
                          className="font-mono text-[10px]"
                        >
                          {tool}
                        </Badge>
                      ))}
                    </div>
                  ) : null}

                  {msg.insights && msg.insights.length > 0 ? (
                    <div className="rounded-lg border border-emerald-200 bg-emerald-50/60 p-2.5 text-xs text-emerald-950 space-y-1">
                      <p className="flex items-center gap-1.5 font-semibold text-emerald-800">
                        <Lightbulb className="h-3.5 w-3.5" />
                        Verified Insights
                      </p>
                      <ul className="list-disc pl-4 space-y-0.5">
                        {msg.insights.map((insight, idx) => (
                          <li key={idx}>{insight}</li>
                        ))}
                      </ul>
                    </div>
                  ) : null}
                </div>

                {msg.role === "user" ? (
                  <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-neutral-200 text-neutral-700">
                    <User className="h-4 w-4" />
                  </span>
                ) : null}
              </div>
            ))}

            {loading ? (
              <div className="flex items-center gap-2 text-xs text-neutral-500">
                <Loader2 className="h-3.5 w-3.5 animate-spin text-emerald-600" />
                <span>Calculating verified results with Business Brain...</span>
              </div>
            ) : null}
          </div>

          <form
            onSubmit={(e) => {
              e.preventDefault();
              void sendMessage(input);
            }}
            className="flex gap-2"
          >
            <Input
              value={input}
              onChange={(e) => setInput(e.target.value)}
              disabled={loading}
              placeholder="Ask about your sales, expenses, or categories..."
            />
            <Button type="submit" disabled={loading || input.trim().length < 2}>
              <Send className="h-4 w-4" />
              Send
            </Button>
          </form>
        </CardContent>
      </Card>
    </div>
  );
}
