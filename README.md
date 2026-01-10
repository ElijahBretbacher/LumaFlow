# Luma Flow
Luma Flow is a DDC pipeline tool that aims to streamline 3D production, especially in the games sector. As a new 3D/Technical Artist, I find myself frustrated with redundant tasks all throughout the 3D landscpae. So I record all of these redundancies and build myself a library of tools and scripts, neatly packaged inside a GUI to streamline my 3D workflows.
## Feature Suggestions
If you stumble across this repo and want to suggest features I should implement, either as a challenge to me or a gentle nudge towards a cool new feature, don't hesitate to do so by opening a new Issue, or shooting me a message per mail (elijah@bretbacher.com) :D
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
