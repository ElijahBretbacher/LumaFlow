# Luma Flow
Luma Flow is a DDC allaround pipeline tool that aims to streamline 3D production, especially in the games sector.
## Project Structure
Luma Flow is loosly structured around the MVC design principle...
### Model
folders like the "packer" or "renamer" comprise the model.
### View
The folder "luma" holds all interface relevant information, both for CLI and GUI
### Controller
Inside the "pipeline" folder lives all the logic that calls and sends information to the luma folder.
### The DCC Folder
Inside the DCC folder live all DCC-specific scripts. For example, in the maya subfolder are a few custom shelf buttons that can be integrated into lumaflow-created project structures.
## Features
Hardfact Feature List:
- Project Initializer
- Texture Renamer
- Texture Packer
- Project Diagnosis
- Maya Shelf Button Integration