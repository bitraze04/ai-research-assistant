import { z } from "zod";

// Mirrors backend validation (app/domain/dtos/auth.py): email format, password 8–128.
const email = z
  .string()
  .trim()
  .min(1, { error: "Enter your email address." })
  .pipe(z.email({ error: "Enter a valid email address." }));

export const loginSchema = z.object({
  email,
  password: z.string().min(1, { error: "Enter your password." }),
});
export type LoginValues = z.infer<typeof loginSchema>;

export const registerSchema = z
  .object({
    email,
    password: z
      .string()
      .min(8, { error: "Use at least 8 characters." })
      .max(128, { error: "Use at most 128 characters." }),
    confirmPassword: z.string().min(1, { error: "Confirm your password." }),
  })
  .refine((values) => values.password === values.confirmPassword, {
    path: ["confirmPassword"],
    error: "Passwords don't match.",
  });
export type RegisterValues = z.infer<typeof registerSchema>;
