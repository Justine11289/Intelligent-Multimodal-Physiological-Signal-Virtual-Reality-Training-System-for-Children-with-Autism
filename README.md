# Intelligent Multimodal Physiological Signal Virtual Reality Training System for Children with Autism

## Project Overview
Intelligent Multimodal Physiological Signal Virtual Reality Training System is an advanced virtual reality training and objective assessment system specifically designed for children with Autism Spectrum Disorder (ASD). By integrating immersive Unity3D environments with multimodal physiological signal sensing (EEG, eye tracking, and head movement), the system provides a controlled, anxiety-reducing social interaction platform that bridges behavioral dynamics with neural activity

## System Architecture
1. Immersive Virtual Environment (Unity3D)
   * Handles 3D scene rendering, dynamic lighting, and interactive logic for virtual environments.
   * Manages Non-Player Characters (NPCs) and automated event triggers.
2. Multimodal Synchronization
   * Synchronizes data capture across VR head-mounted displays and embedded sensors.
   * Utilizes precise timestamp-matching mechanisms to align gaming events with physiological and behavioral streams.
3. Data Processing & Analytics
   * Perform digital signal filtering, time-frequency transformation, artifact removal, and feature extraction.
   * Conduct statistical analysis and machine learning.

## Hardware & Multimodal Sensors Configuration
1. VR Display & Behavioral Tracking
   * Device: PICO Neo3 Eye Pro Head-Mounted Display (HMD).
   * Tracking Technology: 6DoF spatial positioning tracking with optical sensors, delivering millimeter-level accuracy and minimal latency.
   * Eye Tracking (ET): Integrated eye-tracking sensors capturing gaze coordinates, eye-opening/closing durations, and scanpath lengths.
   * Head Movement (HM): Continuous recording of head translations along Cartesian axes (`X`, `Y`, `Z`) and rotational angles (`Pitch`, `Roll`, `Yaw`).
2. Electroencephalography (EEG)
   * Device: Custom-built dry-electrode EEG acquisition system.
   * Channel Placement: Selected based on the international 10–10 system, targeting 4 key frontocentral, parietal, and occipital channels: `FC3`, `FCz`, `Pz`, and `Oz`.
3. Interactive Controllers & Supplementary Inputs
   * Game Controllers: PICO handheld controllers tracking menu selections, button inputs, and object manipulation.
   * Voice Recognition: Real-time speech input processing to capture verbal responses, verify dialogue alignment, and evaluate expressive communication.
  
## VR Tasks & Modules Design
The system features a structured intervention framework modeled after standardized clinical guidelines such as the Autism Diagnostic Observation Schedule (ADOS):

### Evaluation Module
* Puzzle Game：Assess and train joint attention and turn-taking behavior.
* Balloon Game：Assess and train eye gaze allocation and tracking abilities.
* Cake Game：Assess and train functional play abilities and sharing behaviors.

### Training Module
* Throw Ball Game：Train social responsiveness, emotional awareness, and breathing regulation (integrated with a biofeedback breathing band).
* Card Game：Teach turn-taking, waiting, non-linear cue interpretation, and emotion regulation.
* Block Game：Foster collaboration, conflict resolution, and help-seeking communication.
* Monopoly Game：Consolidate skills learned from previous weeks through board-game mechanics, rule adherence, and multi-scenario task completion.

## Data Preprocessing & Feature Extraction Workflow
* EEG Data
  * Continuous signals are filtered using a Butterworth filter ($0.1\text{--}58\text{ Hz}$) to eliminate power-line interference and low-frequency drift.
  * Signals are segmented into task-specific epochs and transformed into the time-frequency domain via Morlet Wavelet Transform to calculate band power spectral densities across standard frequency bands ($\text{Delta}, \text{Theta}, \text{Alpha}, \text{Beta}, \text{Gamma}$).
* Eye Tracking Data
  * Epoch-based segmentation is applied, followed by the automated removal of zero-values or missing data caused by blinks or signal loss.
  * Computes total scanpath length, maximum displacement, and spatial gaze coordinate statistics ($X/Y$ means and variances).
* Head Movement Data
  * Synchronized temporal segmentation isolates movement intervals corresponding to specific game events.
  * Quantifies translational displacements and rotational ranges/standard deviations across spatial axes to characterize physical engagement styles.

## Analysis topic
1. Paper 1：Introduce and evaluate a virtual reality assessment system that integrates artificial intelligence and multimodal sensing to objectively screen and differentiate between children with autism and children with typical development during a structured game phase.
2. Paper 2：Combining multimodal neurosensing and machine learning, we evaluated its effectiveness in improving social communication and symptoms in children with autism during an 8-week training period.
3. Paper 3：Explore the age-stratified behavioral and neurological responses and differences in children with autism spectrum disorder (ASD) at different developmental stages (preschool (4-7 years) and school age (7-9 years) after receiving 8 weeks of virtual reality (VR) intervention training.
4. Paper4：Explore the neurocognitive compensation mechanisms and behavioral strategies of children with autism in the emotion recognition (EmR) task during the cake game.

## Regulatory Standards
* IRB Ethics Review: Strictly complies with human subject research protocols, with informed consent obtained from legal guardians.
* Safety Standards: Utilizes non-invasive wearable devices meeting pediatric medical device safety standards with no reported side effects.
* Data Privacy: Implements encrypted data transmission and secure storage to safeguard participant privacy.

## Demo video
[![自閉症兒童之智慧多模態生理訊號虛擬實境訓練系統](https://img.youtube.com/vi/4i1corXzWqs/hqdefault.jpg)](https://youtu.be/4i1corXzWqs)
