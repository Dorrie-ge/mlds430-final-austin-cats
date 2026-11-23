# GitHub upload steps

The prepared repository contains source code, dbt models/tests, Airflow setup,
actual execution evidence, and recorded dashboard data. It contains no private
keys or real `.env`/profile configuration.

1. Create a GitHub repository, for example `austin-shelter-cats-pipeline`.
2. Upload the contents of this project directory, including `.github`,
   `.streamlit/config.toml`, and `.gitignore`. Do not upload a ZIP as the only
   repository content; the reviewer should be able to browse the code.
3. If the repository is private, invite **adashofdata** and **Hibb-bb** with read
   access and verify their access before the course deadline.
4. Open the README in GitHub and confirm the architecture diagram and screenshots
   render. Check that `data/demo/` contains the recorded successful batch so the
   app can run without access to your Snowflake account.
5. Follow `docs/VIDEO_OUTLINE.md`, record your own 2-3 minute demo, and submit the
   repository URL plus the recording on Canvas.

If using Git locally, after creating the remote repository:

```sh
git remote add origin https://github.com/YOUR_USERNAME/austin-shelter-cats-pipeline.git
git push -u origin main
```

Replace YOUR_USERNAME with your actual GitHub name. Remote creation, uploads,
collaborator invitations, video recording, and Canvas submission are separate
actions; preparing this directory does not perform them.
