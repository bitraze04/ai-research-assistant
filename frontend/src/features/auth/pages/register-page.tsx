import { zodResolver } from "@hookform/resolvers/zod";
import * as React from "react";
import { useForm } from "react-hook-form";
import { Link, useLocation } from "react-router";

import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { FormField } from "@/components/ui/form-field";
import { Input } from "@/components/ui/input";
import { errorMessage, isApiError } from "@/lib/api/errors";

import { useAuth } from "../auth-context";
import { AuthLayout } from "../components/auth-layout";
import { PasswordInput } from "../components/password-input";
import { registerSchema, type RegisterValues } from "../schemas";

const FIELDS = ["email", "password"] as const;

export function RegisterPage() {
  const { register: createAccount } = useAuth();
  const location = useLocation();
  const [formError, setFormError] = React.useState<string | null>(null);
  const {
    register,
    handleSubmit,
    setError,
    formState: { errors, isSubmitting },
  } = useForm<RegisterValues>({
    resolver: zodResolver(registerSchema),
    defaultValues: { email: "", password: "", confirmPassword: "" },
  });

  const onSubmit = handleSubmit(async ({ email, password }) => {
    setFormError(null);
    try {
      await createAccount(email, password);
    } catch (error) {
      if (isApiError(error) && error.code === "conflict") {
        setError("email", { message: error.message }, { shouldFocus: true });
        return;
      }
      // Server-side validation errors go next to the matching field.
      if (isApiError(error) && error.code === "validation_error") {
        let mapped = false;
        for (const field of FIELDS) {
          const message = error.fieldErrors[field];
          if (message) {
            setError(field, { message });
            mapped = true;
          }
        }
        if (mapped) return;
      }
      setFormError(errorMessage(error));
    }
  });

  return (
    <AuthLayout
      title="Create your account"
      description="Start a private research workspace."
      footer={
        <>
          Already have an account?{" "}
          <Link to="/login" state={location.state} className="font-medium text-primary-text hover:underline">
            Sign in
          </Link>
        </>
      }
    >
      <form onSubmit={onSubmit} noValidate className="grid gap-4">
        {formError && <Alert>{formError}</Alert>}
        <FormField id="email" label="Email" error={errors.email?.message}>
          <Input
            type="email"
            autoComplete="email"
            autoFocus
            placeholder="you@example.com"
            {...register("email")}
          />
        </FormField>
        <FormField
          id="password"
          label="Password"
          error={errors.password?.message}
          hint="At least 8 characters."
        >
          <PasswordInput autoComplete="new-password" {...register("password")} />
        </FormField>
        <FormField id="confirmPassword" label="Confirm password" error={errors.confirmPassword?.message}>
          <PasswordInput autoComplete="new-password" {...register("confirmPassword")} />
        </FormField>
        <Button type="submit" size="lg" className="mt-1 w-full" loading={isSubmitting}>
          Create account
        </Button>
      </form>
    </AuthLayout>
  );
}
