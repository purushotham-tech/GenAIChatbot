
import { useState } from "react";
import axios from "axios";
import {
  Box,
  Button,
  TextField,
  Typography,
  Paper,
  Alert,
  CircularProgress,
} from "@mui/material";

import { loginUser } from "../services/authService";

interface LoginProps {
  onLogin: () => void;
}

function Login({ onLogin }: LoginProps) {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const handleLogin = async (e: React.FormEvent) => {
    e.preventDefault();

    try {
      setLoading(true);
      setError("");

      const response = await loginUser({ email, password });

      localStorage.setItem("access_token", response.access_token);

      onLogin();
    } catch (error: unknown) {
      if (axios.isAxiosError(error)) {
        const message = error.response?.data?.detail;
        setError(
          typeof message === "string"
            ? message
            : "Login failed. Please try again."
        );
      } else {
        setError("Something went wrong. Please try again.");
      }
    } finally {
      setLoading(false);
    }
  };

  return (
    <Paper
      elevation={8}
      sx={{
        width: "100%",
        maxWidth: 400,
        p: 4,
        bgcolor: "#1c222d",
        color: "white",
        borderRadius: 3,
      }}
    >
      <Typography variant="h5" fontWeight="bold" textAlign="center">
        Welcome Back
      </Typography>

      <Typography color="gray" textAlign="center" sx={{ mt: 1, mb: 3 }}>
        Login to your AI workspace
      </Typography>

      <Box component="form" onSubmit={handleLogin}>
        <TextField
          fullWidth
          label="Email"
          type="email"
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          required
          margin="normal"
          InputLabelProps={{ sx: { color: "gray" } }}
          sx={{
            input: { color: "white" },
            "& .MuiOutlinedInput-root fieldset": {
              borderColor: "#465064",
            },
          }}
        />

        <TextField
          fullWidth
          label="Password"
          type="password"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          required
          margin="normal"
          InputLabelProps={{ sx: { color: "gray" } }}
          sx={{
            input: { color: "white" },
            "& .MuiOutlinedInput-root fieldset": {
              borderColor: "#465064",
            },
          }}
        />

        {error && (
          <Alert severity="error" sx={{ mt: 2 }}>
            {error}
          </Alert>
        )}

        <Button
          fullWidth
          type="submit"
          variant="contained"
          disabled={loading}
          sx={{ mt: 3, py: 1.3, borderRadius: 2 }}
        >
          {loading ? <CircularProgress size={22} color="inherit" /> : "Login"}
        </Button>
      </Box>
    </Paper>
  );
}

export default Login;
