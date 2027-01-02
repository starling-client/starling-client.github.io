# Starling site

The website for Starling, a Rust implementation of Minecraft: Java Edition for Android

## Local development

You need **Ruby** and **Bundler** in order to work with this site

Once you got them both, simply run:

```sh
bundle install
bundle exec jekyll serve
```

This will also install **Jekyll**, a static site generator used to generate this site

## Update site data

```sh
python3 scripts/update_data.py
```

## License

The website source is MIT licensed; see [LICENSE](LICENSE)
