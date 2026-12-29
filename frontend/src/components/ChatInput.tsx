import { useState } from "react";
import { Box, TextField, IconButton } from "@mui/material";
import SendIcon from "@mui/icons-material/Send";

interface Props {
  onSend: (message: string) => void;
  disabled?: boolean;
}

const ChatInput = ({ onSend, disabled = false }: Props) => {
  const [message, setMessage] = useState("");

  const handleSend = () => {
    const trimmedMessage = message.trim();

    if (!trimmedMessage || disabled) return;

    onSend(trimmedMessage);
    setMessage("");
  };

  return (
    <Box sx={{ display: "flex", gap: 1, p: 2 }}>
      <TextField
        fullWidth
        placeholder="Ask me anything..."
        value={message}
        onChange={(event) => setMessage(event.target.value)}
        onKeyDown={(event) => {
          if (event.key === "Enter" && !event.shiftKey) {
            event.preventDefault();
            handleSend();
          }
        }}
        disabled={disabled}
        sx={{
          "& .MuiOutlinedInput-root": {
            bgcolor: "#252a35",
            color: "white",
          },
        }}
      />

      <IconButton
        onClick={handleSend}
        disabled={disabled || !message.trim()}
        sx={{
          bgcolor: "#2563eb",
          color: "white",
          "&:hover": { bgcolor: "#1d4ed8" },
        }}
      >
        <SendIcon />
      </IconButton>
    </Box>
  );
};

export default ChatInput;