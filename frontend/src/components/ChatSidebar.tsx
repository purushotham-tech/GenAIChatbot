
import { useState } from "react";

import {
  Box,
  Button,
  Divider,
  List,
  ListItemButton,
  ListItemText,
  Typography,
  TextField,
  Avatar,
  IconButton,
  Tooltip,
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions
} from "@mui/material";

import AddIcon from "@mui/icons-material/Add";
import SearchIcon from "@mui/icons-material/Search";
import LogoutIcon from "@mui/icons-material/Logout";
import DeleteIcon from "@mui/icons-material/Delete";
import EditIcon from "@mui/icons-material/Edit";

import type { Conversation } from "../services/conversationService";

interface Props {
  conversations: Conversation[];
  selectedConversationId: string | null;
  userName: string;
  onNewChat: () => void;
  onSelectConversation: (id: string) => void;
  onDeleteConversation: (id: string) => void;
  onRenameConversation: (id: string, title: string) => void;
  onLogout: () => void;
}

const ChatSidebar = ({
  conversations,
  selectedConversationId,
  userName,
  onNewChat,
  onSelectConversation,
  onDeleteConversation,
  onRenameConversation,
  onLogout
}: Props) => {

  const [searchTerm, setSearchTerm] = useState("");
  const [renameDialogOpen, setRenameDialogOpen] = useState(false);
  const [selectedId, setSelectedId] = useState("");
  const [newTitle, setNewTitle] = useState("");

  const filteredConversations = conversations.filter((conversation) =>
    conversation.title.toLowerCase().includes(searchTerm.toLowerCase())
  );

  const handleDelete = (id: string) => {
    const confirmed = window.confirm(
      "Are you sure you want to delete this conversation?"
    );

    if (confirmed) {
      onDeleteConversation(id);
    }
  };

  const handleOpenRename = (
    id: string,
    currentTitle: string
  ) => {
    setSelectedId(id);
    setNewTitle(currentTitle);
    setRenameDialogOpen(true);
  };

  const handleRename = () => {
    const trimmedTitle = newTitle.trim();

    if (!trimmedTitle || trimmedTitle.length > 80) {
      return;
    }

    onRenameConversation(selectedId, trimmedTitle);
    setRenameDialogOpen(false);
  };

  return (
    <Box
      sx={{
        width: 280,
        height: "100%",
        bgcolor: "#171d27",
        color: "white",
        display: "flex",
        flexDirection: "column",
        borderRight: "1px solid #303846"
      }}
    >
      {/* Header */}
      <Box sx={{ p: 2 }}>
        <Typography variant="h6" fontWeight="bold" mb={2}>
          GenAI Chatbot
        </Typography>

        <Button
          fullWidth
          variant="contained"
          startIcon={<AddIcon />}
          onClick={onNewChat}
        >
          New Chat
        </Button>

        {/* Search */}
        <TextField
          fullWidth
          size="small"
          placeholder="Search conversations"
          value={searchTerm}
          onChange={(event) => setSearchTerm(event.target.value)}
          sx={{
            mt: 2,
            "& .MuiOutlinedInput-root": {
              color: "white",
              "& fieldset": {
                borderColor: "#303846"
              }
            },
            "& input::placeholder": {
              color: "#9ca3af",
              opacity: 1
            }
          }}
          InputProps={{
            startAdornment: (
              <SearchIcon sx={{ mr: 1, color: "#9ca3af" }} />
            )
          }}
        />
      </Box>

      <Divider sx={{ borderColor: "#303846" }} />

      {/* Chat History */}
      <Box sx={{ px: 2, pt: 2 }}>
        <Typography variant="subtitle2" color="#9ca3af">
          Chat History
        </Typography>
      </Box>

      <List sx={{ flex: 1, overflowY: "auto" }}>
        {filteredConversations.map((conversation) => (
          <ListItemButton
            key={conversation.conversation_id}
            selected={
              selectedConversationId === conversation.conversation_id
            }
            onClick={() =>
              onSelectConversation(conversation.conversation_id)
            }
            sx={{
              mx: 1,
              borderRadius: 2,
              color: "white",
              "&.Mui-selected": {
                bgcolor: "#303846"
              },
              "&:hover": {
                bgcolor: "#252d3a"
              }
            }}
          >
            <ListItemText
              primary={conversation.title}
              primaryTypographyProps={{
                noWrap: true,
                fontSize: 14
              }}
            />

            {/* Rename */}
            <Tooltip title="Rename conversation">
              <IconButton
                size="small"
                onClick={(event) => {
                  event.stopPropagation();
                  handleOpenRename(
                    conversation.conversation_id,
                    conversation.title
                  );
                }}
                sx={{ color: "#9ca3af" }}
              >
                <EditIcon fontSize="small" />
              </IconButton>
            </Tooltip>

            {/* Delete */}
            <Tooltip title="Delete conversation">
              <IconButton
                size="small"
                onClick={(event) => {
                  event.stopPropagation();
                  handleDelete(conversation.conversation_id);
                }}
                sx={{ color: "#9ca3af" }}
              >
                <DeleteIcon fontSize="small" />
              </IconButton>
            </Tooltip>
          </ListItemButton>
        ))}

        {filteredConversations.length === 0 && (
          <Typography
            variant="body2"
            color="#9ca3af"
            textAlign="center"
            sx={{ mt: 2 }}
          >
            No conversations found
          </Typography>
        )}
      </List>

      <Divider sx={{ borderColor: "#303846" }} />

      {/* User Details */}
      <Box sx={{ p: 2 }}>
        <Box sx={{ display: "flex", alignItems: "center", gap: 1, mb: 2 }}>
          <Avatar sx={{ bgcolor: "#475569" }}>
            {userName.charAt(0).toUpperCase()}
          </Avatar>

          <Typography fontWeight="medium" noWrap>
            {userName}
          </Typography>
        </Box>

        <Button
          fullWidth
          variant="outlined"
          color="error"
          startIcon={<LogoutIcon />}
          onClick={onLogout}
        >
          Logout
        </Button>
      </Box>

      {/* Rename Dialog */}
      <Dialog
        open={renameDialogOpen}
        onClose={() => setRenameDialogOpen(false)}
        fullWidth
        maxWidth="xs"
      >
        <DialogTitle>Rename Conversation</DialogTitle>

        <DialogContent>
          <TextField
            autoFocus
            fullWidth
            margin="dense"
            label="Conversation title"
            value={newTitle}
            onChange={(event) => setNewTitle(event.target.value)}
            inputProps={{ maxLength: 80 }}
          />
        </DialogContent>

        <DialogActions>
          <Button onClick={() => setRenameDialogOpen(false)}>
            Cancel
          </Button>

          <Button
            variant="contained"
            onClick={handleRename}
            disabled={!newTitle.trim() || newTitle.trim().length > 80}
          >
            Save
          </Button>
        </DialogActions>
      </Dialog>
    </Box>
  );
};

export default ChatSidebar;
