"use client";

import { useEffect } from "react";
import { useRouter } from "next/navigation";

/**
 * OAuth callback page — handles the redirect from Cognito Hosted UI.
 * Amplify automatically exchanges the code for tokens.
 */
export default function AuthCallbackPage() {
  const router = useRouter();

  useEffect(() => {
    // Amplify handles the token exchange automatically on page load.
    // After tokens are stored, redirect to the main canvas.
    const timer = setTimeout(() => {
      router.replace("/");
    }, 1000);

    return () => clearTimeout(timer);
  }, [router]);

  return (
    <div className="flex h-screen items-center justify-center">
      <p className="text-gray-600">Signing you in...</p>
    </div>
  );
}
