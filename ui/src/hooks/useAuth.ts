import { useEffect, useState } from "react";
import { apiAuths } from "../api_client/apiAuths";
import { getApiErrorMessage } from "../api_client/apiClient";
import { useAuthStore } from "../store/authStore";
import type { LoginInput, SignupInput } from "../schemas/auth";

type AuthRequestState = {
  error: string;
  success: string;
  isSubmitting: boolean;
};

const initialRequestState: AuthRequestState = {
  error: "",
  success: "",
  isSubmitting: false,
};

export function useSignup() {
  const [state, setState] = useState(initialRequestState);

  function clearFeedback() {
    setState((current) => ({ ...current, error: "", success: "" }));
  }

  async function submitSignup(payload: SignupInput) {
    setState({ ...initialRequestState, isSubmitting: true });
    try {
      await apiAuths.signup(payload);
      setState({
        ...initialRequestState,
        success: "Account created. Check your inbox for the email verification link.",
      });
    } catch (error: unknown) {
      setState({
        ...initialRequestState,
        error: getApiErrorMessage(
          error,
          "The service could not be reached. Check your connection and try again.",
        ),
      });
    }
  }

  return { ...state, clearFeedback, submitSignup };
}

export function useLogin() {
  const [state, setState] = useState(initialRequestState);
  const setSession = useAuthStore((store) => store.setSession);

  function clearFeedback() {
    setState((current) => ({ ...current, error: "", success: "" }));
  }

  async function submitLogin(payload: LoginInput) {
    setState({ ...initialRequestState, isSubmitting: true });
    try {
      const response = await apiAuths.login(payload);
      setSession(response.tenant);
      setState({ ...initialRequestState, success: "Signed in successfully." });
    } catch (error: unknown) {
      setState({
        ...initialRequestState,
        error: getApiErrorMessage(
          error,
          "The service could not be reached. Check your connection and try again.",
        ),
      });
    }
  }

  return { ...state, clearFeedback, submitLogin };
}

export function useVerifyEmail(token: string | null) {
  const [verification, setVerification] = useState(() => ({
    token,
    error: token ? "" : "This verification link is missing its token.",
    success: "",
    loading: Boolean(token),
  }));

  useEffect(() => {
    if (!token) {
      return;
    }

    let active = true;
    apiAuths
      .verifyEmail(token)
      .then(() => {
        if (active) {
          setVerification({
            token,
            error: "",
            success: "Your email is verified. You can now sign in.",
            loading: false,
          });
        }
      })
      .catch((reason: unknown) => {
        if (active) {
          setVerification({
            token,
            error: getApiErrorMessage(
              reason,
              "The service could not be reached. Try opening the link again.",
            ),
            success: "",
            loading: false,
          });
        }
      });

    return () => {
      active = false;
    };
  }, [token]);

  if (verification.token !== token) {
    return {
      error: token ? "" : "This verification link is missing its token.",
      success: "",
      loading: Boolean(token),
    };
  }

  return {
    error: verification.error,
    success: verification.success,
    loading: verification.loading,
  };
}
