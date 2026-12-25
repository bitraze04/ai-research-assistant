/** Friendly aliases for generated API schema types. */
import type { components } from "./schema";

type Schemas = components["schemas"];

export type User = Schemas["UserRead"];
export type Token = Schemas["Token"];
export type ChatSession = Schemas["ChatSessionRead"];
export type ChatSessionDetail = Schemas["ChatSessionDetail"];
export type Message = Schemas["MessageRead"];
export type MessageRole = Schemas["MessageRole"];
export type Citation = Schemas["CitationRead"];
export type ToolCallSummary = Schemas["ToolCallSummary"];
export type AskResponse = Schemas["AskResponse"];
export type Document = Schemas["DocumentRead"];
export type DocumentStatus = Schemas["DocumentStatus"];
export type UsageSummary = Schemas["UsageSummary"];
