# Configure pre-commit
https://pre-commit.com/

Once you installed all packages from the project, you should have pre-commit installed as well.
This means that you can now run the following command to install the pre-commit hooks:
```
pre-commit install
```

This will create a `.git/hooks/pre-commit` file that will run the
pre-commit checks before each commit, based on the configuration from the
`.pre-commit-config.yaml` file.
