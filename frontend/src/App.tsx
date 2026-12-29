
import { useEffect, useState } from "react";
import axios from "axios";
import { Box, Typography } from "@mui/material";

import ChatWindow from "./components/ChatWindow";
import Login from "./pages/Login";
import Register from "./pages/Register";

function App() {
  const [isAuthenticated, setIsAuthenticated] = useState(
    Boolean(localStorage.getItem("access_token"))
  );

  const [showRegister, setShowRegister] = useState(false);

  useEffect(() => {
    const interceptorId = axios.interceptors.response.use(
      (response) => response,
      (error: unknown) => {
        if (
          axios.isAxiosError(error) &&
          error.response?.status === 401
        ) {
          localStorage.removeItem("access_token");
          setIsAuthenticated(false);
        }

        return Promise.reject(error);
      }
    );

    return () => {
      axios.interceptors.response.eject(interceptorId);
    };
  }, []);

  const handleLogin = () => {
    setIsAuthenticated(true);
  };

  return (
    <Box
      sx={{
        minHeight: "100vh",
        bgcolor: "#141821",
        display: "flex",
        flexDirection: "column",
        alignItems: "center",
        p: 3,
      }}
    >
      <Typography
        variant="h4"
        color="white"
        sx={{ mb: 3, fontWeight: "bold" }}
      >
        GenAI Chatbot
      </Typography>

      {!isAuthenticated ? (
        <>
          {showRegister ? (
            <>
              <Register
                onRegister={() => setShowRegister(false)}
              />
              <button onClick={() => setShowRegister(false)}>
                Already have an account? Login
              </button>
            </>
          ) : (
            <>
              <Login onLogin={handleLogin} />
              <button onClick={() => setShowRegister(true)}>
                Create an account
              </button>
            </>
          )}
        </>
      ) : (
        <>
          <Box
            sx={{
              width: "100%",
              maxWidth: 900,
              height: "75vh",
              bgcolor: "#1c222d",
              borderRadius: 3,
              border: "1px solid #303846",
              overflow: "hidden",
            }}
          >
            <ChatWindow />
          </Box>

        </>
      )}
    </Box>
  );
}

export default App;
