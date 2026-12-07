# Current M8 application and short-window verification

The final application source is `02ee6523f809f903b820fe2d769e3d9f7876e00b`, tree `4449dc76b15193e593537b4da0e80f92f8ba69ce`. Its successor commits publish the evidence and retain identical application, generated asset, test and dependency inputs. The owner revision `dbf7863aa2958dfc9e2b9110d2ecc811a8915138` introduced the two-row compact World toolbar and remains in the branch history.

The larger toolbar exposed a clipping bug in Explore at 500×352 and 390×320. In both cases the active cluster graph's Zoom button was completely outside the visible area. The narrow, short Explore view now gives the graph sufficient height for its camera controls while preserving Discover within the existing workspace. Pointer tests zoom the loaded canvas, confirm a changed viewBox and use Fit to restore it. The new cases and five related Chromium cases passed. All 236 frontend cases passed and a repeat build matched the committed assets byte for byte.

The prior broad Cloud qualification remains attributable to its documented source. The prior published candidate passed all 110 cases in a sequential Chromium run with the hosted module order. The owner's subsequent revision passed that hosted Chromium job and the hosted Ubuntu and Windows backend jobs, plus 10 focused local browser cases and all frontend cases. GitHub's macOS check on that revision was canceled during runner acquisition with a hosted ARM capacity annotation.

The exact current ZIP includes refreshed Chromium comparisons, the short Explore example, paired screenshots, case evidence, fixture and reproduction scripts. Use the current branch head and its automatic workflow results to judge hosted packaging. The separately authorized installed Windows qualification and retrieval of the original Devin register remain necessary for complete milestone acceptance.

[Short-window review finding](https://github.com/suraj-singh12/sentri-face-edge/pull/120#discussion_r4828089315) · [Preceding owner revision CI](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/47860668354) · [Live PR checks](https://github.com/suraj-singh12/sentri-face-edge/pull/120/checks)
