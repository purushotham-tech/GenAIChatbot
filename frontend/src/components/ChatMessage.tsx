import { Box, Paper, Typography } from "@mui/material";
import type { ChatMessage as ChatMessageType } from "../types/chat";

interface Props {
  message: ChatMessageType;
}

const ChatMessage = ({ message }: Props) => {
  const isUser = message.role === "user";

  return (
    <Box
      sx={{
        display: "flex",
        justifyContent: isUser ? "flex-end" : "flex-start",
        mb: 2,
      }}
    >
      <Paper
        elevation={0}
        sx={{
          p: 2,
          maxWidth: "75%",
          bgcolor: isUser ? "#2563eb" : "#252a35",
          color: "#ffffff",
          borderRadius: 3,
        }}
      >
        <Typography variant="body1">
          {message.content}
        </Typography>
      </Paper>
    </Box>
  );
};

export default ChatMessage;