"use client";

import ArrowForwardIcon from "@mui/icons-material/ArrowForward";
import AccountTreeOutlinedIcon from "@mui/icons-material/AccountTreeOutlined";
import BoltOutlinedIcon from "@mui/icons-material/BoltOutlined";
import AttachFileIcon from "@mui/icons-material/AttachFile";
import CancelIcon from "@mui/icons-material/Cancel";
import CheckCircleOutlineIcon from "@mui/icons-material/CheckCircleOutlineOutlined";
import DescriptionOutlinedIcon from "@mui/icons-material/DescriptionOutlined";
import ExpandMoreIcon from "@mui/icons-material/ExpandMore";
import InfoOutlinedIcon from "@mui/icons-material/InfoOutlined";
import LinkOutlinedIcon from "@mui/icons-material/LinkOutlined";
import SourceOutlinedIcon from "@mui/icons-material/SourceOutlined";
import SyncOutlinedIcon from "@mui/icons-material/SyncOutlined";
import WarningAmberOutlinedIcon from "@mui/icons-material/WarningAmberOutlined";
import Accordion from "@mui/material/Accordion";
import AccordionDetails from "@mui/material/AccordionDetails";
import AccordionSummary from "@mui/material/AccordionSummary";
import Alert from "@mui/material/Alert";
import Box from "@mui/material/Box";
import Button from "@mui/material/Button";
import Chip from "@mui/material/Chip";
import CircularProgress from "@mui/material/CircularProgress";
import Dialog from "@mui/material/Dialog";
import DialogActions from "@mui/material/DialogActions";
import DialogContent from "@mui/material/DialogContent";
import DialogTitle from "@mui/material/DialogTitle";
import IconButton from "@mui/material/IconButton";
import MenuItem from "@mui/material/MenuItem";
import Paper from "@mui/material/Paper";
import Snackbar from "@mui/material/Snackbar";
import Stack from "@mui/material/Stack";
import TextField from "@mui/material/TextField";
import Typography from "@mui/material/Typography";
import { useRouter } from "next/navigation";
import { useState, type ChangeEvent, type FormEvent } from "react";
import { fetchRepositoryBranches, type RepositoryType } from "../lib/github";
import { setupRepository } from "../lib/repositories";

const REFERENCE_DOC_ACCEPT = ".pdf,.doc,.docx,.md";
const REFERENCE_DOC_FORMATS = ["PDF (.pdf)", "Word (.doc, .docx)", "Markdown (.md)"];

type ChangeDetectionMethod = "webhook" | "polling";

function fileKey(file: File): string {
  return `${file.name}-${file.size}-${file.lastModified}`;
}

export default function RepoFormView() {
  const router = useRouter();
  const [repoName, setRepoName] = useState("");
  const [repoLink, setRepoLink] = useState("");
  const [repositoryType, setRepositoryType] = useState<RepositoryType>("public");
  const [personalAccessToken, setPersonalAccessToken] = useState("");
  const [changeDetectionMethod, setChangeDetectionMethod] =
    useState<ChangeDetectionMethod>("webhook");
  const [branches, setBranches] = useState<string[]>([]);
  const [selectedBranch, setSelectedBranch] = useState("");
  const [branchLookupLoading, setBranchLookupLoading] = useState(false);
  const [branchLookupError, setBranchLookupError] = useState("");
  const [branchLookupComplete, setBranchLookupComplete] = useState(false);
  const [submitError, setSubmitError] = useState("");
  const [submitLoading, setSubmitLoading] = useState(false);
  const [files, setFiles] = useState<File[]>([]);
  const [duplicateFileMessage, setDuplicateFileMessage] = useState("");
  const [dialogOpen, setDialogOpen] = useState(false);
  const [submittedRepositoryId, setSubmittedRepositoryId] = useState<number | null>(null);

  function handleRepositoryUrlChange(value: string) {
    setRepoLink(value);
    setRepoName("");
    setBranches([]);
    setSelectedBranch("");
    setBranchLookupError("");
    setBranchLookupComplete(false);
    setSubmitError("");
  }

  function resetBranchLookup() {
    setBranches([]);
    setSelectedBranch("");
    setBranchLookupError("");
    setBranchLookupComplete(false);
    setSubmitError("");
  }

  function handleRepositoryTypeChange(value: string) {
    if (value !== "public" && value !== "private") {
      return;
    }
    setRepositoryType(value);
    if (value === "public") {
      setPersonalAccessToken("");
    }
    resetBranchLookup();
  }

  async function handleRepositoryUrlBlur() {
    if (!repoLink.trim() || branchLookupLoading || branchLookupComplete) {
      return;
    }

    setBranchLookupLoading(true);
    setBranchLookupError("");
    setBranchLookupComplete(false);
    setBranches([]);
    setSelectedBranch("");
    setSubmitError("");

    try {
      const result = await fetchRepositoryBranches(
        repoLink.trim(),
        repositoryType,
        repositoryType === "private" ? personalAccessToken.trim() : undefined,
      );
      setRepoName(result.repository_name);
      setBranches(result.branches);
      setBranchLookupComplete(true);
    } catch (error) {
      setBranchLookupError(
        error instanceof Error ? error.message : "An unexpected error occurred while checking the repository.",
      );
    } finally {
      setBranchLookupLoading(false);
    }
  }

  function handleFileSelection(event: ChangeEvent<HTMLInputElement>) {
    const selectedFiles = Array.from(event.currentTarget.files ?? []);
    setDuplicateFileMessage("");
    const seenKeys = new Set(files.map(fileKey));
    const filesToAdd: File[] = [];
    const duplicateNames = new Set<string>();

    selectedFiles.forEach((file) => {
      const key = fileKey(file);
      if (seenKeys.has(key)) {
        duplicateNames.add(file.name);
        return;
      }
      seenKeys.add(key);
      filesToAdd.push(file);
    });

    if (filesToAdd.length > 0) {
      setFiles((currentFiles) => [...currentFiles, ...filesToAdd]);
    }
    if (duplicateNames.size === 1) {
      setDuplicateFileMessage(`"${Array.from(duplicateNames)[0]}" is already selected.`);
    } else if (duplicateNames.size > 1) {
      setDuplicateFileMessage(`${duplicateNames.size} files are already selected.`);
    }

    event.currentTarget.value = "";
  }

  function removeFile(fileToRemove: File) {
    const keyToRemove = fileKey(fileToRemove);
    setFiles((currentFiles) => currentFiles.filter((file) => fileKey(file) !== keyToRemove));
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (submitLoading) {
      return;
    }
    if (!selectedBranch || !branches.includes(selectedBranch)) {
      setSubmitError("Wait for the GitHub lookup to finish and select a branch before submitting.");
      return;
    }
    setSubmitError("");
    setSubmitLoading(true);
    try {
      const result = await setupRepository(
        repoLink.trim(),
        selectedBranch,
        repositoryType,
        personalAccessToken.trim(),
        files,
      );
      setPersonalAccessToken("");
      setRepoName(result.repository_name);
      setSubmittedRepositoryId(result.repository_id);
      setDialogOpen(true);
    } catch (error) {
      setSubmitError(
        error instanceof Error ? error.message : "Repository setup failed. Please try again.",
      );
    } finally {
      setSubmitLoading(false);
    }
  }

  const preparationItems = [
    {
      icon: <SourceOutlinedIcon fontSize="small" />,
      title: "Repository name",
      description: "Use the GitHub owner/repository format, such as octocat/hello-world.",
    },
    {
      icon: <LinkOutlinedIcon fontSize="small" />,
      title: "Repository link",
      description: "Paste the GitHub URL, for example https://github.com/owner/repository.",
    },
    {
      icon: <AccountTreeOutlinedIcon fontSize="small" />,
      title: "Branch to analyze",
      description: "Choose a branch after entering the repository URL. This field is required.",
    },
    {
      icon: <BoltOutlinedIcon fontSize="small" />,
      title: "Change detection",
      description:
        "GitHub webhook is recommended. Polling requires backend configuration and is not yet connected to analysis.",
    },
    {
      icon: <DescriptionOutlinedIcon fontSize="small" />,
      title: "Reference documents (optional)",
      description:
        "Architecture notes, API specifications, or test plans can provide context. PDF, Word, and Markdown files are accepted.",
    },
  ];

  const prerequisiteSteps =
    changeDetectionMethod === "webhook"
      ? [
          <Typography key="deploy" variant="body2">
            Deploy the API so GitHub can reach it over public HTTPS.
          </Typography>,
          <Typography key="settings" variant="body2">
            In your repository, open <strong>Settings → Webhooks → Add webhook</strong>.
          </Typography>,
          <Box key="url">
            <Typography variant="body2">Use this payload URL:</Typography>
            <Typography
              component="code"
              variant="body2"
              sx={{
                display: "block",
                mt: 0.75,
                p: 1.25,
                bgcolor: "background.paper",
                border: 1,
                borderColor: "divider",
                borderRadius: 1.25,
                fontFamily: "monospace",
                overflowWrap: "anywhere",
              }}
            >
              https://YOUR_API_HOST/webhook/trigger
            </Typography>
            <Typography variant="caption" color="text.secondary" sx={{ display: "block", mt: 0.5 }}>
              Replace YOUR_API_HOST with your deployed API host; localhost will not work.
            </Typography>
          </Box>,
          <Typography key="events" variant="body2">
            Choose <strong>application/json</strong>, select <strong>Just the push event</strong>,
            keep the webhook active, then save it.
          </Typography>,
          <Typography key="test" variant="body2">
            Push a commit to the repository to test the webhook delivery.
          </Typography>,
        ]
      : [
          <Typography key="configure" variant="body2">
            Configure the API&apos;s repository and branch settings to match the values entered
            above.
          </Typography>,
          <Typography key="schedule" variant="body2">
            Keep the API service running. Its current polling schedule runs every five minutes.
          </Typography>,
        ];

  return (
    <>
      <Box
        sx={{
          display: "grid",
          gridTemplateColumns: {
            xs: "minmax(0, 1fr)",
            md: "minmax(0, 1.5fr) minmax(260px, 1fr)",
          },
          gridTemplateAreas: {
            xs: '"form" "documents" "prerequisites"',
            md: '"form documents" "prerequisites prerequisites"',
          },
          gap: { xs: 2, md: 3 },
          alignItems: "start",
        }}
      >
        <Accordion
          disableGutters
          defaultExpanded={false}
          aria-labelledby="change-detection-title"
          sx={{
            gridArea: "prerequisites",
            border: 1,
            borderColor: "divider",
            borderRadius: 2,
            boxShadow: "0 8px 24px rgba(15, 23, 42, 0.06)",
            "&:before": { display: "none" },
            overflow: "hidden",
          }}
        >
          <AccordionSummary
            expandIcon={<ExpandMoreIcon />}
            aria-controls="change-detection-content"
            id="change-detection-summary"
            sx={{
              px: { xs: 2, sm: 2.5 },
              py: 1,
              "& .MuiAccordionSummary-content": { my: 1.5 },
              "& .MuiAccordionSummary-content.Mui-expanded": { my: 1.5 },
            }}
          >
            <Stack
              direction="row"
              spacing={1.5}
              sx={{ width: "100%", pr: 1, alignItems: "center" }}
            >
              <Box
                aria-hidden="true"
                sx={{
                  display: "grid",
                  placeItems: "center",
                  width: 42,
                  height: 42,
                  flexShrink: 0,
                  borderRadius: 1.5,
                  bgcolor: "primary.main",
                  color: "primary.contrastText",
                }}
              >
                {changeDetectionMethod === "webhook" ? <BoltOutlinedIcon /> : <SyncOutlinedIcon />}
              </Box>
              <Box sx={{ flex: 1, minWidth: 0 }}>
                <Typography
                  id="change-detection-title"
                  variant="h6"
                  component="h2"
                  sx={{ fontWeight: 700, lineHeight: 1.25 }}
                >
                  {changeDetectionMethod === "webhook" ? "GitHub webhook prerequisite" : "Polling setup"}
                </Typography>
                <Typography variant="body2" color="text.secondary" sx={{ mt: 0.25 }}>
                  {changeDetectionMethod === "webhook"
                    ? "Set up push notifications from GitHub to the API."
                    : "Check for repository updates on the backend schedule."}
                </Typography>
              </Box>
              {changeDetectionMethod === "webhook" ? (
                <Chip
                  label="Recommended"
                  color="primary"
                  size="small"
                  variant="outlined"
                  sx={{ display: { xs: "none", sm: "inline-flex" }, fontWeight: 600 }}
                />
              ) : null}
            </Stack>
          </AccordionSummary>
          <AccordionDetails id="change-detection-content" sx={{ px: { xs: 2, sm: 2.5 }, pt: 0, pb: 2.5 }}>
            <Stack spacing={2}>
              <Typography variant="body2" color="text.secondary">
                {changeDetectionMethod === "webhook"
                  ? "Complete these steps before expecting push events to trigger analysis."
                  : "Polling runs in the API service and does not require a GitHub webhook."}
              </Typography>
              <Stack component="ol" spacing={1.25} sx={{ m: 0, p: 0, listStyle: "none" }}>
                {prerequisiteSteps.map((step, index) => (
                  <Stack
                    component="li"
                    key={index}
                    direction="row"
                    spacing={1.5}
                    sx={{
                      p: 1.5,
                      borderRadius: 1.5,
                      bgcolor: "action.hover",
                      alignItems: "flex-start",
                    }}
                  >
                    <Box
                      aria-hidden="true"
                      sx={{
                        display: "grid",
                        placeItems: "center",
                        width: 30,
                        height: 30,
                        flexShrink: 0,
                        borderRadius: "50%",
                        bgcolor: "primary.main",
                        color: "primary.contrastText",
                        fontWeight: 700,
                        typography: "subtitle2",
                      }}
                    >
                      {index + 1}
                    </Box>
                    <Box sx={{ minWidth: 0, flex: 1, pt: 0.5 }}>{step}</Box>
                  </Stack>
                ))}
              </Stack>
              <Paper
                role="note"
                variant="outlined"
                sx={{
                  display: "flex",
                  alignItems: "flex-start",
                  gap: 1.25,
                  p: 1.5,
                  borderRadius: 1.5,
                  borderColor: "warning.main",
                  bgcolor: "warning.light",
                }}
              >
                <WarningAmberOutlinedIcon
                  aria-hidden="true"
                  fontSize="small"
                  sx={{ mt: 0.125, flexShrink: 0, color: "warning.dark" }}
                />
                <Typography variant="caption" color="text.primary">
                  {changeDetectionMethod === "webhook"
                    ? "Security note: this backend does not currently verify GitHub webhook signatures. A webhook secret is not enforced by the endpoint; add signature verification before using it in production."
                    : "Polling is currently configured on the backend, not saved by this form. The existing poll job checks the latest commit but does not yet trigger analysis."}
                </Typography>
              </Paper>
            </Stack>
          </AccordionDetails>
        </Accordion>

        <Paper
          component="aside"
          variant="outlined"
          aria-labelledby="repository-details-title"
          sx={{
            gridArea: "documents",
            p: { xs: 2, sm: 2.5 },
            borderRadius: 2,
            boxShadow: "0 8px 24px rgba(15, 23, 42, 0.06)",
          }}
        >
          <Stack direction="row" spacing={1.5} sx={{ alignItems: "center" }}>
            <Box
              aria-hidden="true"
              sx={{
                display: "grid",
                placeItems: "center",
                width: 42,
                height: 42,
                flexShrink: 0,
                borderRadius: 1.5,
                bgcolor: "primary.main",
                color: "primary.contrastText",
              }}
            >
              <InfoOutlinedIcon />
            </Box>
            <Box>
              <Typography
                id="repository-details-title"
                variant="h6"
                component="h2"
                sx={{ fontWeight: 700, lineHeight: 1.25 }}
              >
                What to prepare
              </Typography>
              <Typography variant="body2" color="text.secondary" sx={{ mt: 0.25 }}>
                A quick checklist before you get started
              </Typography>
            </Box>
          </Stack>
          <Stack component="ul" spacing={1.25} sx={{ mt: 2.5, p: 0, listStyle: "none" }}>
            {preparationItems.map((item) => (
              <Stack
                component="li"
                key={item.title}
                direction="row"
                spacing={1.5}
                sx={{
                  p: 1.25,
                  borderRadius: 1.5,
                  bgcolor: "action.hover",
                  alignItems: "flex-start",
                }}
              >
                <Box
                  aria-hidden="true"
                  sx={{
                    display: "grid",
                    placeItems: "center",
                    width: 34,
                    height: 34,
                    flexShrink: 0,
                    borderRadius: 1,
                    bgcolor: "background.paper",
                    color: "primary.main",
                  }}
                >
                  {item.icon}
                </Box>
                <Box sx={{ minWidth: 0 }}>
                  <Typography variant="subtitle2" sx={{ fontWeight: 600 }}>
                    {item.title}
                  </Typography>
                  <Typography variant="body2" color="text.secondary" sx={{ mt: 0.25 }}>
                    {item.description}
                  </Typography>
                </Box>
              </Stack>
            ))}
          </Stack>
        </Paper>

        <Paper
          component="section"
          variant="outlined"
          aria-labelledby="repository-setup-title"
          sx={{ gridArea: "form", p: { xs: 2.5, sm: 3 } }}
        >
          <Stack component="form" spacing={3} onSubmit={handleSubmit}>
            <Box>
              <Typography
                id="repository-setup-title"
                variant="h5"
                component="h2"
                sx={{ fontWeight: 600 }}
              >
                Repository setup
              </Typography>
              <Typography variant="body2" color="text.secondary" sx={{ mt: 0.75 }}>
                Enter your repository details and add any reference documents.
              </Typography>
            </Box>

            <TextField
              label="Repository name"
              name="repo_name"
              value={repoName}
              onChange={(event) => setRepoName(event.target.value)}
              required
              fullWidth
              disabled={submitLoading}
              autoComplete="organization"
              placeholder="owner/repository"
              helperText="Use the GitHub owner/repository format."
            />
            <TextField
              select
              label="Repository type"
              name="repository_type"
              value={repositoryType}
              onChange={(event) => handleRepositoryTypeChange(event.target.value)}
              onBlur={handleRepositoryUrlBlur}
              required
              fullWidth
              disabled={branchLookupLoading || submitLoading}
              helperText="Choose whether this GitHub repository is public or private."
            >
              <MenuItem value="public">Public</MenuItem>
              <MenuItem value="private">Private</MenuItem>
            </TextField>
            {repositoryType === "private" ? (
              <>
                <TextField
                  label="Personal access token (PAT)"
                  name="github_pat"
                  type="password"
                  value={personalAccessToken}
                  onChange={(event) => {
                    setPersonalAccessToken(event.target.value);
                    resetBranchLookup();
                  }}
                  onBlur={handleRepositoryUrlBlur}
                  required
                  fullWidth
                  disabled={branchLookupLoading || submitLoading}
                  autoComplete="new-password"
                  helperText="Required to read private repository branches and content. Encrypted before it is stored."
                />
                <Accordion
                  disableGutters
                  sx={{ borderRadius: 1.5, "&:before": { display: "none" } }}
                >
                  <AccordionSummary expandIcon={<ExpandMoreIcon />}>
                    <Typography variant="body2" sx={{ fontWeight: 600 }}>
                      How to create a GitHub PAT
                    </Typography>
                  </AccordionSummary>
                  <AccordionDetails>
                    <Stack spacing={1}>
                      <Typography variant="body2">
                        Create a fine-grained token in{" "}
                        <a
                          href="https://github.com/settings/personal-access-tokens/new"
                          target="_blank"
                          rel="noopener noreferrer"
                        >
                          GitHub settings
                        </a>
                        .
                      </Typography>
                      <Typography variant="body2">
                        Select only the repository you want to analyze, then grant read-only{" "}
                        <strong>Contents</strong> access. GitHub also requires read-only{" "}
                        <strong>Metadata</strong> access.
                      </Typography>
                      <Typography variant="caption" color="text.secondary">
                        The backend stores this token encrypted. Use HTTPS when deploying, keep the
                        token private, and revoke it from GitHub settings when no longer needed.
                      </Typography>
                    </Stack>
                  </AccordionDetails>
                </Accordion>
              </>
            ) : null}
            <TextField
              label="Repository link"
              name="repo_link"
              type="url"
              value={repoLink}
              onChange={(event) => handleRepositoryUrlChange(event.target.value)}
              onBlur={handleRepositoryUrlBlur}
              required
              fullWidth
              disabled={branchLookupLoading || submitLoading}
              placeholder="https://github.com/owner/repository"
              helperText="Only GitHub.com repository URLs are supported. Click outside this field to load branches."
              sx={{ "& .MuiFormHelperText-root": { minHeight: "1.25em" } }}
            />

            {branchLookupLoading ? (
              <Alert
                role="status"
                severity="info"
                variant="outlined"
                icon={<CircularProgress size={18} />}
                sx={{ borderRadius: 1.5 }}
              >
                Looking up repository branches...
              </Alert>
            ) : null}
            {branchLookupError ? (
              <Alert severity="error" variant="outlined" sx={{ borderRadius: 1.5 }}>
                {branchLookupError}
              </Alert>
            ) : null}
            {branchLookupComplete ? (
              <Alert
                severity={branches.length > 0 ? "success" : "warning"}
                variant="outlined"
                sx={{ borderRadius: 1.5 }}
              >
                {branches.length > 0
                  ? `Repository verified. Found ${branches.length} ${branches.length === 1 ? "branch" : "branches"}.`
                  : "Repository verified, but no branches were returned."}
              </Alert>
            ) : null}

            <TextField
              select
              label="Repository branch"
              name="repo_branch"
              value={selectedBranch}
              onChange={(event) => {
                setSelectedBranch(event.target.value);
                setSubmitError("");
              }}
              required
              fullWidth
              disabled={branches.length === 0 || branchLookupLoading || submitLoading}
              helperText={
                branches.length > 0
                  ? "Choose the branch to analyze."
                  : "Move focus out of the repository URL field to load branches."
              }
            >
              {branches.map((branch) => (
                <MenuItem key={branch} value={branch}>
                  {branch}
                </MenuItem>
              ))}
            </TextField>
            <TextField
              select
              label="Change detection method"
              name="change_detection_method"
              value={changeDetectionMethod}
              onChange={(event) => {
                const method = event.target.value;
                if (method === "webhook" || method === "polling") {
                  setChangeDetectionMethod(method);
                }
              }}
              fullWidth
              disabled={submitLoading}
              helperText="Choose a setup guide. GitHub webhook is recommended for near-instant updates."
            >
              <MenuItem value="webhook">GitHub webhook (Recommended)</MenuItem>
              <MenuItem value="polling">Polling (every 5 minutes)</MenuItem>
            </TextField>
            {submitError ? (
              <Alert severity="error" variant="outlined" role="alert" sx={{ borderRadius: 1.5 }}>
                {submitError}
              </Alert>
            ) : null}

            <Stack spacing={1.5}>
              <Button
                component="label"
                variant="outlined"
                startIcon={<AttachFileIcon />}
                disabled={submitLoading}
                sx={{ alignSelf: "flex-start" }}
              >
                Add reference documents
                <input
                  hidden
                  type="file"
                  multiple
                  accept={REFERENCE_DOC_ACCEPT}
                  onChange={handleFileSelection}
                />
              </Button>
              <Paper
                variant="outlined"
                sx={{ p: 1.5, borderRadius: 1.5, bgcolor: "action.hover" }}
              >
                <Stack spacing={1}>
                  <Stack direction="row" spacing={1} sx={{ alignItems: "center" }}>
                    <DescriptionOutlinedIcon
                      aria-hidden="true"
                      fontSize="small"
                      sx={{ color: "primary.main" }}
                    />
                    <Box>
                      <Typography variant="subtitle2" sx={{ fontWeight: 600 }}>
                        Optional reference documents
                      </Typography>
                      <Typography variant="caption" color="text.secondary">
                        Architecture notes, API specs, or test plans can provide useful context.
                      </Typography>
                    </Box>
                  </Stack>
                  <Box
                    role="list"
                    aria-label="Accepted document formats"
                    sx={{ display: "flex", flexWrap: "wrap", gap: 0.75 }}
                  >
                    {REFERENCE_DOC_FORMATS.map((format) => (
                      <Chip
                        key={format}
                        role="listitem"
                        label={format}
                        size="small"
                        variant="outlined"
                        sx={{ bgcolor: "background.paper" }}
                      />
                    ))}
                  </Box>
                </Stack>
              </Paper>

              {files.length > 0 ? (
                <Paper variant="outlined" sx={{ overflow: "hidden", borderRadius: 1.5 }}>
                  <Stack
                    direction="row"
                    spacing={1}
                    sx={{
                      px: 1.5,
                      py: 1,
                      bgcolor: "action.hover",
                      alignItems: "center",
                      justifyContent: "space-between",
                    }}
                  >
                    <Stack direction="row" spacing={1} sx={{ alignItems: "center" }}>
                      <Typography id="attached-documents-title" variant="subtitle2" sx={{ fontWeight: 600 }}>
                        Attached documents
                      </Typography>
                      <Chip label={files.length} size="small" color="primary" />
                    </Stack>
                    <Button
                      size="small"
                      color="inherit"
                      disabled={submitLoading}
                      onClick={() => setFiles([])}
                      aria-label="Remove all attached documents"
                    >
                      Clear all
                    </Button>
                  </Stack>
                  <Box
                    role="list"
                    aria-labelledby="attached-documents-title"
                    sx={{
                      display: "grid",
                      gridTemplateColumns: { xs: "minmax(0, 1fr)", sm: "repeat(2, minmax(0, 1fr))" },
                      gap: 1,
                      maxHeight: 224,
                      overflowY: "auto",
                      p: 1.25,
                      alignContent: "start",
                    }}
                  >
                    {files.map((file) => (
                      <Paper
                        role="listitem"
                        key={fileKey(file)}
                        variant="outlined"
                        sx={{ minWidth: 0, borderRadius: 1.25 }}
                      >
                        <Stack
                          direction="row"
                          spacing={1}
                          sx={{ minWidth: 0, px: 1, py: 0.5, alignItems: "center" }}
                        >
                          <AttachFileIcon
                            aria-hidden="true"
                            fontSize="small"
                            sx={{ flexShrink: 0, color: "primary.main" }}
                          />
                          <Typography
                            variant="body2"
                            title={file.name}
                            noWrap
                            sx={{ minWidth: 0, flex: 1 }}
                          >
                            {file.name}
                          </Typography>
                          <IconButton
                            aria-label={`Remove ${file.name}`}
                            title={`Remove ${file.name}`}
                            onClick={() => removeFile(file)}
                            disabled={submitLoading}
                            size="small"
                            sx={{ flexShrink: 0 }}
                          >
                            <CancelIcon fontSize="small" />
                          </IconButton>
                        </Stack>
                      </Paper>
                    ))}
                  </Box>
                </Paper>
              ) : null}
            </Stack>

            <Button
              type="submit"
              variant="contained"
              size="large"
              sx={{ alignSelf: "center", width: "fit-content" }}
              disabled={branchLookupLoading || submitLoading}
              startIcon={submitLoading ? <CircularProgress size={18} color="inherit" /> : undefined}
            >
              {submitLoading ? "Setting up repository..." : "Submit repository information"}
            </Button>
          </Stack>
        </Paper>
      </Box>

      <Dialog
        open={dialogOpen}
        onClose={() => setDialogOpen(false)}
        aria-labelledby="repo-submitted-title"
        aria-describedby="repo-submitted-description"
        fullWidth
        maxWidth="sm"
        sx={{ "& .MuiDialog-paper": { borderRadius: 3 } }}
      >
        <DialogTitle
          id="repo-submitted-title"
          sx={{ px: { xs: 2.5, sm: 3 }, pt: 3, pb: 1.5 }}
        >
          <Stack direction="row" spacing={1.75} sx={{ alignItems: "center" }}>
            <Box
              aria-hidden="true"
              sx={{
                display: "grid",
                placeItems: "center",
                width: 48,
                height: 48,
                flexShrink: 0,
                borderRadius: 2,
                bgcolor: "success.light",
                color: "success.dark",
              }}
            >
              <CheckCircleOutlineIcon />
            </Box>
            <Box>
              <Typography variant="h6" component="h2" sx={{ fontWeight: 700, lineHeight: 1.25 }}>
                Repository setup is complete
              </Typography>
              <Typography variant="body2" color="text.secondary" sx={{ mt: 0.4 }}>
                Your repository was initialized successfully.
              </Typography>
            </Box>
          </Stack>
        </DialogTitle>
        <DialogContent sx={{ px: { xs: 2.5, sm: 3 }, pt: 1, pb: 2.5 }}>
          <Stack spacing={2.25}>
            <Typography id="repo-submitted-description" variant="body2" color="text.secondary">
              Review the repository details and what to do next.
            </Typography>
            <Paper
              variant="outlined"
              sx={{ p: 2, borderRadius: 2, bgcolor: "action.hover" }}
            >
              <Stack spacing={1.5}>
                <Box>
                  <Typography variant="caption" color="text.secondary">
                    REPOSITORY
                  </Typography>
                  <Typography
                    variant="subtitle1"
                    sx={{ fontWeight: 700, overflowWrap: "anywhere", mt: 0.25 }}
                  >
                    {repoName}
                  </Typography>
                </Box>
                <Box sx={{ display: "flex", flexWrap: "wrap", gap: 1 }}>
                  <Chip
                    icon={<AccountTreeOutlinedIcon />}
                    label={selectedBranch}
                    size="small"
                    variant="outlined"
                    sx={{ bgcolor: "background.paper", maxWidth: "100%" }}
                  />
                  <Chip
                    icon={<DescriptionOutlinedIcon />}
                    label={`${files.length} reference ${files.length === 1 ? "document" : "documents"}`}
                    size="small"
                    variant="outlined"
                    sx={{ bgcolor: "background.paper" }}
                  />
                  <Chip
                    icon={<BoltOutlinedIcon />}
                    label={changeDetectionMethod === "webhook" ? "Webhook guide" : "Polling guide"}
                    size="small"
                    variant="outlined"
                    sx={{ bgcolor: "background.paper" }}
                  />
                </Box>
              </Stack>
            </Paper>
            <Alert severity="info" variant="outlined" sx={{ borderRadius: 1.5 }}>
              The change-detection choice is guidance only; configure it separately to enable
              automatic updates.
            </Alert>
            <Box>
              <Typography variant="subtitle2" sx={{ fontWeight: 700, mb: 1 }}>
                Next steps
              </Typography>
              <Stack component="ol" spacing={1} sx={{ m: 0, p: 0, listStyle: "none" }}>
                {[
                  changeDetectionMethod === "webhook"
                    ? "Configure the GitHub push webhook"
                    : "Configure backend polling for this repository",
                  "Review the changes detected for this repository",
                  "Select changes to prepare an analysis",
                ].map((step, index) => (
                  <Stack
                    component="li"
                    key={step}
                    direction="row"
                    spacing={1.25}
                    sx={{
                      alignItems: "center",
                      p: 1.25,
                      borderRadius: 1.5,
                      bgcolor: "action.hover",
                    }}
                  >
                    <Box
                      aria-hidden="true"
                      sx={{
                        display: "grid",
                        placeItems: "center",
                        width: 28,
                        height: 28,
                        flexShrink: 0,
                        borderRadius: "50%",
                        bgcolor: "primary.main",
                        color: "primary.contrastText",
                        typography: "subtitle2",
                        fontWeight: 700,
                      }}
                    >
                      {index + 1}
                    </Box>
                    <Typography variant="body2">{step}</Typography>
                  </Stack>
                ))}
              </Stack>
            </Box>
          </Stack>
        </DialogContent>
        <DialogActions sx={{ px: { xs: 2.5, sm: 3 }, pb: 2.5, gap: 1 }}>
          <Button onClick={() => setDialogOpen(false)} color="inherit" sx={{ borderRadius: 1.5 }}>
            Close
          </Button>
          <Button
            variant="contained"
            endIcon={<ArrowForwardIcon />}
            disabled={submittedRepositoryId === null}
            sx={{ borderRadius: 1.5, px: 2 }}
            onClick={() => {
              if (submittedRepositoryId !== null) {
                router.push(`/dashboard?repository_id=${submittedRepositoryId}`);
              }
            }}
          >
            Continue to dashboard
          </Button>
        </DialogActions>
      </Dialog>
      <Snackbar
        open={duplicateFileMessage.length > 0}
        autoHideDuration={3500}
        onClose={() => setDuplicateFileMessage("")}
        anchorOrigin={{ vertical: "top", horizontal: "right" }}
      >
        <Alert
          onClose={() => setDuplicateFileMessage("")}
          severity="warning"
          variant="filled"
          sx={{ width: "100%", borderRadius: 2, boxShadow: 3 }}
        >
          {duplicateFileMessage}
        </Alert>
      </Snackbar>
    </>
  );
}
