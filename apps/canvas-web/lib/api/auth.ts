/**
 * Cognito SSO authentication via Hosted UI + PKCE.
 * Uses @aws-amplify/auth for token management.
 */

import { Amplify } from "@aws-amplify/core";
import { signIn, signOut, fetchAuthSession, getCurrentUser } from "@aws-amplify/auth";

// Configure Amplify — values from environment
Amplify.configure({
  Auth: {
    Cognito: {
      userPoolId: process.env.NEXT_PUBLIC_COGNITO_USER_POOL_ID ?? "",
      userPoolClientId: process.env.NEXT_PUBLIC_COGNITO_CLIENT_ID ?? "",
      loginWith: {
        oauth: {
          domain: process.env.NEXT_PUBLIC_COGNITO_DOMAIN ?? "",
          scopes: ["openid", "email", "profile"],
          redirectSignIn: [
            typeof window !== "undefined"
              ? `${window.location.origin}/auth/callback`
              : "http://localhost:3000/auth/callback",
          ],
          redirectSignOut: [
            typeof window !== "undefined"
              ? window.location.origin
              : "http://localhost:3000",
          ],
          responseType: "code",
        },
      },
    },
  },
});

export async function getAccessToken(): Promise<string | null> {
  try {
    const session = await fetchAuthSession();
    return session.tokens?.accessToken?.toString() ?? null;
  } catch {
    return null;
  }
}

export async function getIdToken(): Promise<string | null> {
  try {
    const session = await fetchAuthSession();
    return session.tokens?.idToken?.toString() ?? null;
  } catch {
    return null;
  }
}

export async function isAuthenticated(): Promise<boolean> {
  try {
    await getCurrentUser();
    return true;
  } catch {
    return false;
  }
}

export async function logout(): Promise<void> {
  await signOut();
}

export { signIn, getCurrentUser };
