import streamlit as st
import google.generativeai as genai
from PIL import Image
import io

# --- Page Configuration ---
st.set_page_config(layout="wide", page_title="AI Character & Scene Generator")

st.title("AI Character & Scene Generator")
st.write("A two-step tool: Generate a character, then create scenes with them.")

# --- Initialize Session State ---
# This will hold the generated character image data to pass between tabs
if 'character_image' not in st.session_state:
    st.session_state.character_image = None
if 'temp_char_img' not in st.session_state:
    st.session_state.temp_char_img = None


# --- Sidebar for API Key ---
st.sidebar.header("Configuration")
api_key = st.sidebar.text_input("Enter your Google API Key", type="password")

if not api_key:
    st.sidebar.warning("Please enter your Google API Key to use the generator.")
    st.stop()

try:
    genai.configure(api_key=api_key)
except Exception as e:
    st.sidebar.error(f"Invalid API Key: {e}")
    st.stop()

# --- Main App Interface with Tabs ---
tab1, tab2 = st.tabs(["1. Generate a New Character", "2. Create a Scene with Character"])

# --- TAB 1: Generate a New Character from a Prompt ---
with tab1:
    st.header("Describe the Character You Want to Create")
    st.info("Be descriptive! Mention style (photorealistic, illustration), features, lighting, and clothing.")

    character_prompt_text = st.text_area(
        "Example: A photorealistic close-up portrait of an elderly Japanese ceramicist, with deep wrinkles and a gentle, knowing smile. The scene is illuminated by soft, natural light from a window. Captured with a 50mm lens.",
        height=150,
        key="character_prompt"
    )

    if st.button("Generate Character"):
        st.session_state.temp_char_img = None # Reset previous temp image
        if not character_prompt_text:
            st.error("Please provide a text prompt to describe the character.")
        else:
            with st.spinner("Generating your character... This may take a moment."):
                try:
                    model = genai.GenerativeModel("gemini-2.5-flash-image-preview")
                    response = model.generate_content(character_prompt_text)

                    generated_image = None
                    for part in response.parts:
                        if part.inline_data:
                            # Save the raw image data to a temporary state variable
                            st.session_state.temp_char_img = part.inline_data.data
                            generated_image = Image.open(io.BytesIO(st.session_state.temp_char_img))
                            break

                    if not generated_image:
                         st.error("Image generation failed. The model did not return an image. Please try again.")

                except Exception as e:
                    st.error(f"An error occurred: {e}")
    
    # Display the generated image and the "Use" button outside the generate button's scope
    if st.session_state.temp_char_img:
        st.header("Generated Character")
        st.image(st.session_state.temp_char_img, use_container_width=True, caption="Happy with this character?")
        if st.button("✅ Use this Character for Scene"):
            # On confirmation, move the temp image to the permanent state for the next tab
            st.session_state.character_image = st.session_state.temp_char_img
            st.success("Character saved! Go to the 'Create a Scene' tab to use it.")


# --- TAB 2: Create a Scene with an Existing Character ---
with tab2:
    st.header("Upload Your Assets to Create a Scene")

    col1, col2, col3 = st.columns(3)

    with col1:
        st.subheader("1. AI Character's Face (Required)")
        
        # --- MODIFIED: Display the character with a "Remove" button ---
        if st.session_state.character_image:
            st.write("**Character from Generator:**")
            
            img_col, btn_col = st.columns([3, 1])
            with img_col:
                st.image(st.session_state.character_image, width=150, caption="Primary Face")
            
            with btn_col:
                if st.button("Remove", key="remove_char"):
                    st.session_state.character_image = None
                    st.rerun() # Rerun to update the UI immediately

            st.info("This character will be used. You can upload more angles below.")

        face_samples = st.file_uploader(
            "Upload additional images/angles for consistency.",
            type=["png", "jpg", "jpeg"],
            accept_multiple_files=True,
            key="face_uploader"
        )
        if face_samples:
            st.write(f"{len(face_samples)} additional face samples uploaded.")
            for uploaded_file in face_samples:
                st.image(uploaded_file, width=150)

    with col2:
        st.subheader("2. Outfit (Optional)")
        outfit_image = st.file_uploader(
            "Upload an image of the outfit.",
            type=["png", "jpg", "jpeg"],
            key="outfit_uploader"
        )
        if outfit_image:
            st.image(outfit_image, caption="Outfit Image", use_container_width=True)

    with col3:
        st.subheader("3. Location (Optional)")
        place_image = st.file_uploader(
            "Upload an image of the location.", type=["png", "jpg", "jpeg"], key="place_uploader"
        )
        if place_image:
            st.image(place_image, caption="Location Image", use_container_width=True)

    st.header("Describe the Scene")
    scene_prompt_text = st.text_area(
        "Set the pose, vibe, or action (e.g., 'casually leaning against a wall, smiling, holding a coffee cup').",
        height=100,
        key="scene_prompt"
    )

    if st.button("Generate Scene Image"):
        # The primary requirement is now either a generated character or an uploaded one
        if not face_samples and not st.session_state.character_image:
            st.error("Please upload a character face or generate one in the first tab.")
        elif not scene_prompt_text:
            st.error("Please provide a text prompt to describe the scene.")
        else:
            with st.spinner("Generating your scene... This may take a moment."):
                try:
                    prompt_parts = []
                    
                    if st.session_state.character_image:
                        char_img_from_state = Image.open(io.BytesIO(st.session_state.character_image))
                        prompt_parts.append(char_img_from_state)
                    
                    for face_sample in face_samples:
                        image = Image.open(face_sample)
                        prompt_parts.append(image)
                    
                    prompt_parts.append("Use the provided face samples for the character's face. ")

                    if outfit_image:
                        outfit_img = Image.open(outfit_image)
                        prompt_parts.append(outfit_img)
                        prompt_parts.append("The character should be wearing this outfit. ")

                    if place_image:
                        place_img = Image.open(place_image)
                        prompt_parts.append(place_img)
                        prompt_parts.append("The scene should be at this location. ")

                    prompt_parts.append(
                        f"Generate a realistic photo. The character should be in the following pose/vibe: {scene_prompt_text}. "
                        "Do not include any watermarks or emojis"
                    )

                    model = genai.GenerativeModel("gemini-2.5-flash-image-preview")
                    response = model.generate_content(prompt_parts)

                    generated_image = None
                    for part in response.parts:
                        if part.inline_data:
                            generated_image_data = part.inline_data.data
                            generated_image = Image.open(io.BytesIO(generated_image_data))
                            break 

                    if generated_image:
                        st.header("Generated Scene")
                        st.image(generated_image, use_container_width=True, caption="Right-click to save this image.")
                    else:
                        st.error("Image generation failed. The model did not return an image. Please try again.")
                except Exception as e:
                    st.error(f"An error occurred: {e}")

st.sidebar.markdown("---")
st.sidebar.info(
    "This application uses the Gemini 2.5 Flash Image Preview model. "
    "Ensure you have a valid Google API key with the necessary permissions."
)