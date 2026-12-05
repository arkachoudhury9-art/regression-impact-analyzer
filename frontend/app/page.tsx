import AccountTreeOutlinedIcon from "@mui/icons-material/AccountTreeOutlined";
import AssessmentOutlinedIcon from "@mui/icons-material/AssessmentOutlined";
import ArrowForwardIcon from "@mui/icons-material/ArrowForward";
import ShieldOutlinedIcon from "@mui/icons-material/ShieldOutlined";
import Box from "@mui/material/Box";
import Button from "@mui/material/Button";
import Container from "@mui/material/Container";
import Paper from "@mui/material/Paper";
import Stack from "@mui/material/Stack";
import Typography from "@mui/material/Typography";
import AppHeader from "../components/AppHeader";

const highlights = [
  {
    icon: <AccountTreeOutlinedIcon color="primary" />,
    title: "Understand every change",
    description: "See modified files organized by category and commit.",
  },
  {
    icon: <ShieldOutlinedIcon color="primary" />,
    title: "Spot regression risk",
    description: "Review low, medium, and high criticality changes at a glance.",
  },
  {
    icon: <AssessmentOutlinedIcon color="primary" />,
    title: "Prepare focused analysis",
    description: "Select changes and generate an AI-assisted risk overview.",
  },
];

export default function Home() {
  return (
    <Box sx={{ minHeight: "100vh", bgcolor: "background.default" }}>
      <AppHeader />
      <Container component="main" maxWidth="lg" sx={{ py: { xs: 5, md: 10 } }}>
        <Stack spacing={{ xs: 5, md: 8 }}>
          <Paper
            variant="outlined"
            sx={{
              position: "relative",
              overflow: "hidden",
              p: { xs: 3, sm: 5, md: 7 },
              borderRadius: 4,
              background:
                "linear-gradient(130deg, rgba(227,242,253,0.9) 0%, rgba(255,255,255,1) 60%)",
            }}
          >
            <Box sx={{ maxWidth: 720 }}>
              <Typography
                variant="overline"
                color="primary.main"
                sx={{ fontWeight: 700, letterSpacing: 1.5 }}
              >
                Safer releases start with clarity
              </Typography>
              <Typography
                variant="h2"
                component="h2"
                sx={{
                  mt: 1,
                  fontSize: { xs: "2.25rem", sm: "3.25rem" },
                  lineHeight: 1.1,
                  fontWeight: 700,
                  letterSpacing: "-0.04em",
                }}
              >
                Know the impact of every code change.
              </Typography>
              <Typography
                variant="h6"
                color="text.secondary"
                sx={{ mt: 2, maxWidth: 640, fontWeight: 400, lineHeight: 1.6 }}
              >
                Regression Impact Analyzer organizes repository changes, highlights potential
                regression risks, and helps your team focus review where it matters most.
              </Typography>
              <Button
                href="/repo-form"
                variant="contained"
                size="large"
                endIcon={<ArrowForwardIcon />}
                sx={{ mt: 4, px: 3, py: 1.25, borderRadius: 2 }}
              >
                Start here
              </Button>
            </Box>
          </Paper>

          <Box>
            <Typography variant="h5" component="h3" sx={{ mb: 1, fontWeight: 700 }}>
              From repository to risk overview
            </Typography>
            <Typography variant="body1" color="text.secondary" sx={{ mb: 3 }}>
              Get a useful picture of your changes in three simple steps.
            </Typography>
            <Box
              sx={{
                display: "grid",
                gridTemplateColumns: {
                  xs: "minmax(0, 1fr)",
                  md: "repeat(3, minmax(0, 1fr))",
                },
                gap: 2,
              }}
            >
              {highlights.map((highlight, index) => (
                <Paper
                  key={highlight.title}
                  variant="outlined"
                  sx={{ p: 2.5, borderRadius: 2.5, height: "100%" }}
                >
                  <Stack spacing={1.5}>
                    <Stack direction="row" spacing={1.25} sx={{ alignItems: "center" }}>
                      <Box
                        sx={{
                          width: 40,
                          height: 40,
                          display: "grid",
                          placeItems: "center",
                          borderRadius: 1.5,
                          bgcolor: "primary.light",
                        }}
                      >
                        {highlight.icon}
                      </Box>
                      <Typography variant="subtitle1" sx={{ fontWeight: 700 }}>
                        {index + 1}. {highlight.title}
                      </Typography>
                    </Stack>
                    <Typography variant="body2" color="text.secondary">
                      {highlight.description}
                    </Typography>
                  </Stack>
                </Paper>
              ))}
            </Box>
          </Box>
        </Stack>
      </Container>
    </Box>
  );
}
